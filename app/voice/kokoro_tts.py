"""
Kokoro TTS Implementation.

TTS implementation using local Kokoro model for offline speech synthesis.
Supports multiple languages and 100+ voices.
"""

import asyncio
import logging
from collections.abc import AsyncIterator
from pathlib import Path

from app.voice.exceptions import ModelNotInitializedException, TTSException

logger = logging.getLogger(__name__)


class KokoroTTSImplementation:
    """
    Kokoro TTS-based speech synthesis.

    Uses local Kokoro model for offline, high-quality speech synthesis
    with support for multiple languages and voices.
    """

    def __init__(
        self,
        model_path: str | Path,
        voices_path: str | Path | None = None,
        device: str = "cpu",
        default_voice: str = "af_bella",  # Default American English voice
        default_speed: float = 1.0,
    ):
        """
        Initialize Kokoro TTS.

        Args:
            model_path: Path to Kokoro model file (.pth)
            voices_path: Path to voices directory (default: model_path/voices)
            device: Device to run on ("cpu", "cuda", "mps", or "auto")
                   auto: Automatically select best device (CUDA > MPS > CPU)
            default_voice: Default voice identifier
            default_speed: Default speech speed (0.5-2.0)
        """
        self.model_path = Path(model_path)
        self.voices_path = Path(voices_path) if voices_path else self.model_path.parent / "voices"

        # 智能设备选择 (优先级: CUDA > MPS > CPU)
        if device == "auto":
            import torch

            if torch.cuda.is_available():
                self.device = "cuda"
                logger.info("Kokoro TTS: CUDA GPU detected, using CUDA acceleration")
            elif torch.backends.mps.is_available():
                self.device = "mps"
                logger.info("Kokoro TTS: MPS (Apple Silicon GPU) detected, using MPS acceleration")
            else:
                self.device = "cpu"
                logger.info("Kokoro TTS: Using CPU")
        else:
            self.device = device
            if device == "mps":
                logger.info("Kokoro TTS: Using MPS (Apple Silicon GPU) acceleration")

        self.default_voice = default_voice
        self.default_speed = default_speed

        self._model = None
        self._voices_cache: dict[str, Path] = {}
        self._ready = False

    async def initialize(self) -> None:
        """Initialize Kokoro TTS model."""
        try:
            logger.info(f"Initializing Kokoro TTS from {self.model_path}")

            if not self.model_path.exists():
                raise TTSException(f"Kokoro model not found: {self.model_path}")

            # Import here to avoid loading heavy dependencies at module level
            try:
                from kokoro import KPipeline
            except ImportError:
                raise TTSException(
                    "Kokoro library not installed. Install with: pip install kokoro-tts"
                )

            # Enable MPS fallback for Apple Silicon (官方推荐)
            if self.device == "mps":
                import os

                os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"
                logger.info("Enabled PYTORCH_ENABLE_MPS_FALLBACK for Apple Silicon GPU")

            # Load model in executor to avoid blocking
            loop = asyncio.get_event_loop()
            self._model = await loop.run_in_executor(
                None,
                lambda: KPipeline(
                    model_path=str(self.model_path),
                    device=self.device,
                ),
            )

            # Load available voices
            if self.voices_path.exists():
                for voice_file in self.voices_path.glob("*.pt"):
                    voice_id = voice_file.stem
                    self._voices_cache[voice_id] = voice_file
                logger.info(f"Loaded {len(self._voices_cache)} voices from {self.voices_path}")
            else:
                logger.warning(f"Voices directory not found: {self.voices_path}")

            # Validate default voice
            if self.default_voice not in self._voices_cache:
                logger.warning(
                    f"Default voice '{self.default_voice}' not found. Using first available voice."
                )
                if self._voices_cache:
                    self.default_voice = next(iter(self._voices_cache))

            self._ready = True
            logger.info("Kokoro TTS initialized successfully")

        except Exception as e:
            raise TTSException(f"Failed to initialize Kokoro TTS: {e}") from e

    async def synthesize(
        self,
        text: str,
        output_path: Path | None = None,
        voice: str | None = None,
        **kwargs,
    ) -> bytes | Path:
        """
        Synthesize text to speech audio.

        Args:
            text: Text to synthesize
            output_path: Optional path to save audio file
            voice: Voice identifier (uses default if None)
            **kwargs: Additional parameters:
                - speed: Speech speed (0.5-2.0, default: 1.0)
                - lang: Language code ('a' for American English, 'b' for British, etc.)

        Returns:
            Audio bytes if output_path is None, otherwise Path

        Raises:
            TTSException: If synthesis fails
        """
        if not self._ready or self._model is None:
            raise ModelNotInitializedException("Kokoro TTS")

        if not text or not text.strip():
            raise TTSException("Text cannot be empty")

        try:
            voice_id = voice or self.default_voice
            speed = kwargs.get("speed", self.default_speed)
            lang = kwargs.get("lang", "a")  # Default: American English

            # Validate voice
            if voice_id not in self._voices_cache:
                raise TTSException(f"Voice '{voice_id}' not found in available voices")

            # Load voice file
            voice_path = self._voices_cache[voice_id]

            # Run synthesis in executor
            loop = asyncio.get_event_loop()
            audio_data = await loop.run_in_executor(
                None,
                lambda: self._model.generate(
                    text=text,
                    voice=str(voice_path),
                    speed=speed,
                    lang=lang,
                ),
            )

            if output_path:
                # Save to file
                output_path = Path(output_path)
                output_path.parent.mkdir(parents=True, exist_ok=True)

                await loop.run_in_executor(
                    None,
                    lambda: output_path.write_bytes(audio_data),
                )

                logger.debug(f"Audio saved to {output_path}")
                return output_path
            else:
                logger.debug(f"Generated {len(audio_data)} bytes of audio")
                return audio_data

        except Exception as e:
            raise TTSException(f"Synthesis failed: {e}") from e

    async def synthesize_stream(
        self,
        text: str,
        voice: str | None = None,
        **kwargs,
    ) -> AsyncIterator[bytes]:
        """
        Synthesize text to speech as audio stream.

        Note: Kokoro doesn't support native streaming, so we generate
        complete audio and yield it as a single chunk.

        Args:
            text: Text to synthesize
            voice: Voice identifier
            **kwargs: Additional parameters

        Yields:
            Audio chunk bytes

        Raises:
            TTSException: If synthesis fails
        """
        if not self._ready or self._model is None:
            raise ModelNotInitializedException("Kokoro TTS")

        if not text or not text.strip():
            raise TTSException("Text cannot be empty")

        try:
            # Generate complete audio
            audio_data = await self.synthesize(
                text=text,
                output_path=None,
                voice=voice,
                **kwargs,
            )

            # Yield as single chunk
            if isinstance(audio_data, bytes):
                yield audio_data

        except Exception as e:
            raise TTSException(f"Stream synthesis failed: {e}") from e

    async def cleanup(self) -> None:
        """Clean up Kokoro TTS resources."""
        if self._model is not None:
            # Kokoro model cleanup
            self._model = None
            self._voices_cache.clear()
            self._ready = False
            logger.info("Kokoro TTS cleaned up")

    @property
    def is_ready(self) -> bool:
        """Check if TTS is ready."""
        return self._ready

    @property
    def available_voices(self) -> list[str]:
        """Get list of available voice identifiers."""
        return list(self._voices_cache.keys())

    async def get_voice_info(self, voice: str) -> dict[str, str]:
        """
        Get information about a specific voice.

        Args:
            voice: Voice identifier

        Returns:
            Dict with voice metadata

        Raises:
            TTSException: If voice not found
        """
        if not self._ready:
            raise ModelNotInitializedException("Kokoro TTS")

        if voice not in self._voices_cache:
            raise TTSException(f"Voice '{voice}' not found")

        voice_path = self._voices_cache[voice]
        return {
            "name": voice,
            "path": str(voice_path),
            "type": "local",
            "model": "kokoro",
        }

    def get_voices_by_language(self, language_code: str) -> list[str]:
        """
        Get voices for a specific language.

        Args:
            language_code: Language code prefix (e.g., "af" for American English)

        Returns:
            List of voice identifiers for the language
        """
        if not self._ready:
            return []

        return [voice_id for voice_id in self._voices_cache if voice_id.startswith(language_code)]
