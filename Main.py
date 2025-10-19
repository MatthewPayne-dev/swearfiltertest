import assemblyai as aai
from assemblyai.streaming.v3 import (
    BeginEvent,
    StreamingClient,
    StreamingClientOptions,
    StreamingError,
    StreamingEvents,
    StreamingParameters,
    StreamingSessionParameters,
    TerminationEvent,
    TurnEvent,
)
import logging
from typing import Type
import pyaudio
import os
import sys
import ctypes
import pygame
import threading
import time

api_key = os.getenv("Assembly_API")


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Base directory to handle exe and normal python runs
base_dir = sys._MEIPASS if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
swear_file_path = os.path.join(base_dir, "swear_words.txt")
alarm_file_path = os.path.join(base_dir, "Alarm.mp3")

with open(swear_file_path, "r", encoding="utf-8") as f:
    swear_words = [line.strip() for line in f if line.strip()]

def play_alarm():
    pygame.mixer.init()
    pygame.mixer.music.load(alarm_file_path)
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        pygame.time.Clock().tick(10)

def flash_image(image_path, duration=5):
    pygame.init()  # initialize pygame once globally
    img = pygame.image.load(image_path)  # preload image

    def show():
        pygame.display.set_caption("⚠️ ALERT!")  # optional title
        info = pygame.display.Info()
        screen_width, screen_height = info.current_w, info.current_h
        screen = pygame.display.set_mode((screen_width, screen_height), pygame.FULLSCREEN)
        scaled_img = pygame.transform.scale(img, (screen_width, screen_height))

        start_time = time.time()
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    running = False

            screen.blit(scaled_img, (0, 0))
            pygame.display.flip()

            if time.time() - start_time > duration:
                running = False

        pygame.quit()

    threading.Thread(target=show, daemon=True).start()

# Global flag to track punishment state
punish_active = False

def punish_swear():
    global punish_active
    if punish_active:
        return  # Already flashing/alarming, ignore new triggers

    punish_active = True
    print("\n" + "="*30)
    print("⚠️  SWEAR WORD DETECTED  ⚠️")
    print("="*30 + "\n")

    threading.Thread(target=play_alarm, daemon=True).start()
    image_path = os.path.join(base_dir, "alarmimage.jpg")

    def finish_flash():
        flash_image(image_path, duration=5)
        time.sleep(5)
        global punish_active
        punish_active = False

    threading.Thread(target=finish_flash, daemon=True).start()

# --------- AUDIO DEVICE SELECTION ---------
def choose_microphone():
    p = pyaudio.PyAudio()
    devices = []
    print("\nAvailable Microphones:")
    for i in range(p.get_device_count()):
        info = p.get_device_info_by_index(i)
        name = info.get("name", "").strip()
        if info and info.get("maxInputChannels", 0) > 0:
            devices.append((i, name))
            print(f"{len(devices)}. {name}")
    p.terminate()

    if not devices:
        print("No valid microphones found!")
        exit(1)

    choice = int(input("\nSelect your microphone: ")) - 1
    return devices[choice][0]
# ------------------------------------------

def on_begin(self: Type[StreamingClient], event: BeginEvent):
    print(f"Session started: {event.id}")

def on_turn(self: Type[StreamingClient], event: TurnEvent):
    if event.end_of_turn and not event.turn_is_formatted:
        sentence = event.transcript.strip()
        if sentence:
            words = sentence.split()
            print("Words detected:")
            for w in words:
                print(w)
                if w.lower() in swear_words:
                    print(f"⚠️ Swear word detected: {w}")
                    punish_swear()

    if event.end_of_turn and not event.turn_is_formatted:
        params = StreamingSessionParameters(format_turns=True)
        self.set_params(params)

def on_terminated(self: Type[StreamingClient], event: TerminationEvent):
    print(f"Session terminated: {event.audio_duration_seconds} seconds of audio processed")

def on_error(self: Type[StreamingClient], error: StreamingError):
    print(f"Error occurred: {error}")

def main():
    mic_index = choose_microphone()

    client = StreamingClient(
        StreamingClientOptions(
            api_key=api_key,
            api_host="streaming.assemblyai.com",
        )
    )

    client.on(StreamingEvents.Begin, on_begin)
    client.on(StreamingEvents.Turn, on_turn)
    client.on(StreamingEvents.Termination, on_terminated)
    client.on(StreamingEvents.Error, on_error)

    client.connect(
        StreamingParameters(
            sample_rate=16000,
            format_turns=True
        )
    )

    try:
        client.stream(
            aai.extras.MicrophoneStream(sample_rate=16000, device_index=mic_index)
        )
    finally:
        client.disconnect(terminate=True)

if __name__ == "__main__":
    main()