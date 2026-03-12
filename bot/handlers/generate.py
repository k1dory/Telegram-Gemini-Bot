from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import logging
import os
import aiohttp
import asyncio

from ..keyboards import (
    get_main_menu,
    get_video_generation_menu,
    get_cancel_button,
    get_back_button
)

logger = logging.getLogger(__name__)

router = Router()


# ==================== STATES ====================

class ImageGeneration(StatesGroup):


class VideoTextGeneration(StatesGroup):




# ==================== IMAGE GENERATION ====================

@router.callback_query(F.data == "generate_image")
async def callback_generate_image(callback: CallbackQuery, state: FSMContext):
    """Начать генерацию изображения"""

    await callback.message.edit_text(
        "🖼 <b>Генерация изображения</b>\n\n"
        "Отправьте мне текстовое описание изображения, которое хотите создать.\n\n"
        "<i>Например: \"Красивый закат над горами в стиле аниме\"</i>",
        reply_markup=get_cancel_button(),
        parse_mode="HTML"
    )
    await callback.answer()


async def process_image_prompt(message: Message, state: FSMContext, db, api, queue):
    """Обработка промпта для изображения"""
    prompt = message.text

    if not prompt or len(prompt) < 3:
        await message.answer("❌ Описание слишком короткое. Попробуйте еще раз.")
        return

    # Проверяем лимиты
    allowed, limit_msg = await db.check_user_limits(message.from_user.id)
    if not allowed:
        await message.answer(f"❌ {limit_msg}", reply_markup=get_main_menu())
        await state.clear()
        return

    # Создаем запись в БД
    generation = await db.create_generation(
        user_id=message.from_user.id,
        generation_type='image',
        prompt=prompt
    )

    # Отправляем сообщение о начале генерации
    status_msg = await message.answer(
        "⏳ Генерирую изображение...\n\n"
        f"📝 Описание: <code>{prompt}</code>",
        parse_mode="HTML"
    )

    try:
        # Добавляем в очередь с rate limiting
        result = await queue.enqueue(
            api.generate_image,
            prompt=prompt,
            resolution="2K",
            aspect_ratio="1:1"
        )

        # Проверяем результат
        if 'url' in result or 'image_url' in result:
            image_url = result.get('url') or result.get('image_url')

            # Скачиваем изображение
            file_path = await download_file(
                image_url,
                f"media/image_{generation.id}.png"
            )

            # Обновляем БД
            await db.update_generation(
                generation.id,
                status='completed',
                file_path=file_path
            )

            # Отправляем изображение пользователю
            await message.answer_photo(
                photo=image_url,
                caption=f"✅ Изображение готово!\n\n📝 Промпт: <code>{prompt}</code>",
                parse_mode="HTML",
                reply_markup=get_main_menu()
            )

            # Удаляем статусное сообщение
            await status_msg.delete()

            # Сохраняем в историю
            await db.add_message(message.from_user.id, 'user', prompt)
            await db.add_message(message.from_user.id, 'assistant', 'Изображение сгенерировано')

        else:
            raise Exception("Не удалось получить URL изображения из ответа API")

    except Exception as e:
        logger.error(f"Error generating image: {e}", exc_info=True)

        await db.update_generation(
            generation.id,
            status='failed',
            error_message=str(e)
        )

        await status_msg.edit_text(
            f"❌ Ошибка генерации изображения:\n\n<code>{str(e)}</code>",
            reply_markup=get_main_menu(),
            parse_mode="HTML"
        )

    await state.clear()


# ==================== VIDEO GENERATION MENU ====================

@router.callback_query(F.data == "generate_video")
async def callback_generate_video(callback: CallbackQuery):
    """Меню генерации видео"""
    await callback.message.edit_text(
        "🎬 <b>Генерация видео</b>\n\n"
        "Выберите тип генерации:",
        reply_markup=get_video_generation_menu(),
        parse_mode="HTML"
    )
    await callback.answer()


# ==================== VIDEO FROM TEXT ====================

@router.callback_query(F.data == "video_from_text")
async def callback_video_from_text(callback: CallbackQuery, state: FSMContext):
    """Начать генерацию видео из текста"""

    await callback.message.edit_text(
        "🎬 <b>Генерация видео из текста</b>\n\n"
        "Отправьте описание сцены (до 500 символов).\n\n"
        "<i>Например: \"Камера пролетает над океаном на закате\"</i>",
        reply_markup=get_cancel_button(),
        parse_mode="HTML"
    )
    await callback.answer()


async def process_video_text_prompt(message: Message, state: FSMContext, db, api, queue):
    """Обработка промпта для видео из текста"""
    prompt = message.text

    if not prompt or len(prompt) < 3:
        await message.answer("❌ Описание слишком короткое. Попробуйте еще раз.")
        return

    if len(prompt) > 500:
        await message.answer("❌ Описание слишком длинное (максимум 500 символов). Попробуйте еще раз.")
        return

    # Проверяем лимиты
    allowed, limit_msg = await db.check_user_limits(message.from_user.id)
    if not allowed:
        await message.answer(f"❌ {limit_msg}", reply_markup=get_main_menu())
        await state.clear()
        return

    # Создаем запись в БД
    generation = await db.create_generation(
        user_id=message.from_user.id,
        generation_type='video',
        prompt=prompt
    )

    status_msg = await message.answer(
        "⏳ Генерирую видео... Это может занять несколько минут.\n\n"
        f"📝 Описание: <code>{prompt}</code>",
        parse_mode="HTML"
    )

    try:
        # Запускаем генерацию
        result = await queue.enqueue(
            api.generate_video_from_text,
            prompt=prompt,
            resolution="720p",
            duration=5
        )

        video_id = result.get('video_id')
        if not video_id:
            raise Exception("Не получен video_id от API")

        await db.update_generation(generation.id, api_job_id=video_id)

        # Ждем завершения в фоновом режиме (не блокируем очередь!)
        await status_msg.edit_text(
            "⏳ Видео генерируется в фоновом режиме...\n\n"
            "Это займет 2-5 минут. Я уведомлю вас когда видео будет готово!\n"
            "Вы можете продолжать пользоваться ботом.",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )

        # Запускаем ожидание в фоновой задаче
        asyncio.create_task(
            wait_and_send_video(
                bot=message.bot,
                user_id=message.from_user.id,
                generation_id=generation.id,
                video_id=video_id,
                prompt=prompt,
                api=api,
                db=db
            )
        )

        # НЕ ждем завершения здесь - освобождаем очередь!
        # Видео будет отправлено асинхронно когда будет готово

    except Exception as e:
        logger.error(f"Error starting video generation: {e}", exc_info=True)

        await db.update_generation(
            generation.id,
            status='failed',
            error_message=str(e)
        )

        await status_msg.edit_text(
            f"❌ Ошибка запуска генерации видео:\n\n<code>{str(e)}</code>",
            reply_markup=get_main_menu(),
            parse_mode="HTML"
        )

    await state.clear()


# ==================== UTILITY FUNCTIONS ====================

async def wait_and_send_video(bot, user_id: int, generation_id: int, video_id: str, prompt: str, api, db):
    """
    Фоновая задача для ожидания генерации видео и отправки пользователю
    НЕ блокирует очередь запросов!
    """
    try:
        # Ожидаем завершения генерации
        video_result = await api.wait_for_video(video_id, check_interval=10, max_wait=600)

        video_url = video_result.get('video_url') or video_result.get('url')
        if not video_url:
            raise Exception("Не получен URL видео из результата")

        # Скачиваем видео
        file_path = await download_file(
            video_url,
            f"media/video_{generation_id}.mp4"
        )

        # Обновляем БД
        await db.update_generation(
            generation_id,
            status='completed',
            file_path=file_path
        )

        # Отправляем видео пользователю
        await bot.send_video(
            chat_id=user_id,
            video=video_url,
            caption=f"✅ Ваше видео готово!\n\n📝 Промпт: <code>{prompt}</code>",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )

        # Сохраняем в историю
        await db.add_message(user_id, 'user', prompt)
        await db.add_message(user_id, 'assistant', 'Видео сгенерировано')

        logger.info(f"Video generation completed for user {user_id}, generation {generation_id}")

    except Exception as e:
        logger.error(f"Error in background video generation: {e}", exc_info=True)

        # Обновляем статус в БД
        await db.update_generation(
            generation_id,
            status='failed',
            error_message=str(e)
        )

        # Уведомляем пользователя об ошибке
        try:
            await bot.send_message(
                chat_id=user_id,
                text=f"❌ Ошибка генерации видео:\n\n<code>{str(e)}</code>",
                parse_mode="HTML",
                reply_markup=get_main_menu()
            )
        except Exception as send_error:
            logger.error(f"Failed to send error message to user: {send_error}")


async def download_file(url: str, file_path: str) -> str:
    """Скачать файл по URL"""
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    timeout = aiohttp.ClientTimeout(total=60)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(url) as response:
            if response.status == 200:
                with open(file_path, 'wb') as f:
                    f.write(await response.read())
                return file_path
            else:
                raise Exception(f"Не удалось скачать файл: HTTP {response.status}")
