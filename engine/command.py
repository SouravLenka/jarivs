"""Voice input, speech output, and command routing for Jarvis."""
import eel
import pyttsx3
import speech_recognition as sr

from engine.config import ASSISTANT_NAME


def _ui_call(function_name: str, value: str) -> None:
    """Call a frontend callback when the Eel window is available."""
    try:
        getattr(eel, function_name)(value)
    except Exception:
        pass


def speak(text: str) -> None:
    """Display and speak a response using the Windows SAPI voice."""
    message = str(text)
    _ui_call("DisplayMessage", message)
    _ui_call("receiverText", message)

    engine = None
    try:
        engine = pyttsx3.init("sapi5")
        voices = engine.getProperty("voices")
        if voices:
            engine.setProperty("voice", voices[0].id)
        engine.setProperty("rate", 174)
        engine.say(message)
        engine.runAndWait()
    except Exception as exc:
        print(f"[Jarvis TTS] {exc}")
    finally:
        if engine is not None:
            try:
                engine.stop()
            except Exception:
                pass


def takecommand(timeout: int = 8, phrase_time_limit: int = 8) -> str:
    """Listen once and return recognized speech, or an empty string."""
    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            print("[Jarvis] Listening...")
            _ui_call("DisplayMessage", "Listening...")
            recognizer.pause_threshold = 0.8
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(
                source,
                timeout=timeout,
                phrase_time_limit=phrase_time_limit,
            )

        # Speech-to-text is being migrated to a local Whisper model. Until that
        # milestone is installed, this legacy recognizer may require internet.
        _ui_call("DisplayMessage", "Recognizing...")
        query = recognizer.recognize_google(audio, language="en-in")
        print(f"[User] {query}")
        _ui_call("DisplayMessage", query)
        return query.lower().strip()
    except sr.WaitTimeoutError:
        speak("I didn't hear anything. Please try again.")
    except sr.UnknownValueError:
        speak("Sorry, I couldn't understand that.")
    except sr.RequestError:
        speak("Speech recognition is unavailable. Please check your internet connection.")
    except Exception as exc:
        print(f"[Jarvis speech input] {exc}")
        speak("I couldn't access the microphone. Please check your microphone settings.")
    return ""


def _route_command(query: str) -> None:
    """Try deterministic actions first, then the local Ollama agent."""
    normalized = " ".join(query.lower().strip().split())
    assistant_prefix = ASSISTANT_NAME.lower() + " "
    if normalized.startswith(assistant_prefix):
        normalized = normalized[len(assistant_prefix):].strip()

    if not normalized:
        speak("Please tell me what you would like me to do.")
        return

    if normalized.startswith("play ") and " on youtube" in normalized:
        from engine.features import PlayYoutube
        PlayYoutube(normalized)
        return

    from engine.desktop import execute_desktop_command
    handled, response = execute_desktop_command(normalized)
    if handled:
        speak(response)
        return

    from engine.ai.agent import run_local_agent
    speak(run_local_agent(query))


@eel.expose
def allCommands(message=None):
    """Handle either microphone input or text entered in the Jarvis UI."""
    try:
        if message is None or message == 1 or message == "":
            query = takecommand()
        else:
            query = str(message).strip()
            _ui_call("senderText", query)

        if not query:
            return

        _route_command(query)
    except Exception as exc:
        print(f"[Jarvis command error] {exc}")
        speak("Something went wrong while processing that command.")
    finally:
        try:
            eel.ShowHood()
        except Exception:
            pass
