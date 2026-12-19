#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import json
import subprocess
import shutil

import sounddevice as sd


# --------------------------------------------------
# НАСТРОЙКИ
# --------------------------------------------------

SAMPLE_RATE = 44100
CHANNELS = 2
CHUNK_SIZE = 16384

CONFIG_FILE = "config.json"


# --------------------------------------------------
# ЧТЕНИЕ КОНФИГУРАЦИИ
# --------------------------------------------------

def load_config():

    try:

        with open(CONFIG_FILE, "r", encoding="utf-8") as file:
            config = json.load(file)

        url = config.get("youtube_url", "").strip()

        if not url:
            raise ValueError("Не указан youtube_url в config.json")

        return config

    except FileNotFoundError:

        print("Ошибка: config.json не найден")
        sys.exit(1)

    except json.JSONDecodeError:

        print("Ошибка: неправильный формат config.json")
        sys.exit(1)

    except ValueError as error:

        print("Ошибка:", error)
        sys.exit(1)


# --------------------------------------------------
# ПРОВЕРКА ЗАВИСИМОСТЕЙ
# --------------------------------------------------

def check_dependencies():

    if not shutil.which("ffmpeg"):
        print("Ошибка: FFmpeg не установлен")
        sys.exit(1)


# --------------------------------------------------
# ВОСПРОИЗВЕДЕНИЕ
# --------------------------------------------------

def play(url):

    ytdlp = None
    ffmpeg = None

    try:

        print("\nПолучаем аудиопоток...")

        ytdlp = subprocess.Popen(
            [
                sys.executable,
                "-m", "yt_dlp",
                "-f", "bestaudio/best",
                "--no-playlist",
                "-o", "-",
                url
            ],
            stdout=subprocess.PIPE
        )

        ffmpeg = subprocess.Popen(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel", "error",
                "-i", "pipe:0",
                "-f", "s16le",
                "-acodec", "pcm_s16le",
                "-ar", str(SAMPLE_RATE),
                "-ac", str(CHANNELS),
                "pipe:1"
            ],
            stdin=ytdlp.stdout,
            stdout=subprocess.PIPE
        )

        ytdlp.stdout.close()

        print("Запускаем воспроизведение...\n")

        with sd.RawOutputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype="int16",
            blocksize=0
        ) as stream:

            while True:

                data = ffmpeg.stdout.read(CHUNK_SIZE)

                if not data:
                    break

                stream.write(data)

        ffmpeg.stdout.close()

        ffmpeg_code = ffmpeg.wait()
        ytdlp_code = ytdlp.wait()

        if ffmpeg_code != 0 or ytdlp_code != 0:
            print("Ошибка получения или декодирования аудио")
        else:
            print("Воспроизведение завершено")

    except KeyboardInterrupt:

        print("\nОстановка проигрывателя...")

    except Exception as error:

        print("\nОшибка:", error)

    finally:

        for process in (ffmpeg, ytdlp):

            if process and process.poll() is None:
                process.terminate()

        for process in (ffmpeg, ytdlp):

            if process:
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":

    check_dependencies()

    config = load_config()

    print("=" * 40)
    print("       HOTEL PLAYER")
    print("=" * 40)

    play(config["youtube_url"])
