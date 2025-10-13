"""
Kokoro TTS Implementation.

TTS implementation using local Kokoro model for offline speech synthesis.
Supports multiple languages and 100+ voices.

Based on official Kokoro API: https://github.com/hexgrad/kokoro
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

    Based on official Kokoro API with KModel and KPipeline.
    """

    def __init__(
        self,
        model_path: str | Path,
        repo_id: str = "hexgrad/Kokoro-82M-v1.1-zh",
        device: str = "cpu",
        default_lang_code: str = "z",  # 'z' for Chinese, 'a' for American English
        default_voice: str = "zf_001",  # Default Chinese female voice
        default_speed: float = 1.0,
    ):
        """
        Initialize Kokoro TTS.

        Args:
            model_path: Path to Kokoro model directory or .pth file
            repo_id: HuggingFace repo ID for model metadata
            device: Device to run on ("cpu", "cuda", or "auto")
            default_lang_code: Language code ('z'=Chinese, 'a'=American English,
                              'b'=British English)
            default_voice: Default voice identifier (e.g., 'zf_001', 'af_maple')
            default_speed: Default speech speed (0.5-2.0)
        """
        self.model_path = Path(model_path)
        if self.model_path.is_dir():
            # Find .pth file in directory
            pth_files = list(self.model_path.glob("*.pth"))
            if pth_files:
                self.model_file = pth_files[0]
            else:
                self.model_file = self.model_path / "model.pth"
        else:
            self.model_file = self.model_path

        self.repo_id = repo_id

        # 智能设备选择 (优先级: CUDA > MPS > CPU)
        if device == "auto":
            import torch

            if torch.cuda.is_available():
                self.device = "cuda"
                logger.info("Kokoro TTS: CUDA GPU detected, using CUDA acceleration")
            elif torch.backends.mps.is_available():
                self.device = "mps"
                logger.info("Kokoro TTS: MPS detected, using Apple Silicon acceleration")
            else:
                self.device = "cpu"
                logger.info("Kokoro TTS: Using CPU")
        else:
            self.device = device

        self.default_lang_code = default_lang_code
        self.default_voice = default_voice
        self.default_speed = default_speed

        self._kmodel = None
        self._pipelines: dict[str, any] = {}  # lang_code -> KPipeline
        self._ready = False

    async def initialize(self) -> None:
        """Initialize Kokoro TTS model and pipelines."""
        try:
            logger.info(f"Initializing Kokoro TTS from {self.model_file}")

            # Import here to avoid loading heavy dependencies at module level
            try:
                from kokoro import KModel, KPipeline
            except ImportError as e:
                raise TTSException(
                    "Kokoro library not installed. Install with: pip install kokoro-tts"
                ) from e

            # Load model in executor to avoid blocking
            loop = asyncio.get_event_loop()

            def _load_model():
                # Use local model file if available to avoid downloading
                if self.model_file.exists():
                    logger.info(f"Loading local model from {self.model_file}")
                    return KModel(repo_id=self.repo_id, model=str(self.model_file)).to(self.device).eval()
                else:
                    logger.info(f"Downloading model from {self.repo_id}")
                    return KModel(repo_id=self.repo_id).to(self.device).eval()

            self._kmodel = await loop.run_in_executor(None, _load_model)

            # Don't pre-create pipelines - they will be created on first use
            # This avoids loading all language models at startup
            self._ready = True
            logger.info("Kokoro TTS model loaded successfully")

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
        Synthesize text to speech audio using Kokoro TTS.

        Args:
            text: Text to synthesize
            output_path: Optional path to save audio file
            voice: Voice identifier (e.g., 'zf_001', 'af_maple')
            **kwargs: Additional parameters:
                - speed: Speech speed (0.5-2.0, default: 1.0)
                - lang_code: Language code ('z', 'a', 'b')

        Returns:
            Audio bytes if output_path is None, otherwise Path

        Raises:
            TTSException: If synthesis fails
        """
        if not self._ready or self._kmodel is None:
            raise ModelNotInitializedException("Kokoro TTS")

        if not text or not text.strip():
            raise TTSException("Text cannot be empty")

        try:
            voice_id = voice or self.default_voice
            speed = kwargs.get("speed", self.default_speed)
            lang_code = kwargs.get("lang_code", self.default_lang_code)

            # Validate language code
            if lang_code not in ["z", "a", "b"]:
                raise TTSException(f"Language code '{lang_code}' not supported. Use 'z', 'a', or 'b'")

            # Get or create pipeline for this language
            if lang_code not in self._pipelines:
                from kokoro import KPipeline

                # Create pipeline in executor to avoid blocking (can take time for zh pipeline)
                def _create_pipeline():
                    return KPipeline(
                        lang_code=lang_code,
                        repo_id=self.repo_id,
                        model=self._kmodel,
                        device=self.device,
                    )

                pipeline = await loop.run_in_executor(None, _create_pipeline)
                self._pipelines[lang_code] = pipeline
                logger.debug(f"Created pipeline for language '{lang_code}'")

            pipeline = self._pipelines[lang_code]

            # Run synthesis in executor
            loop = asyncio.get_event_loop()

            def _generate():
                """Generate audio using Kokoro pipeline."""
                import numpy as np

                generator = pipeline(text, voice=voice_id, speed=speed)
                result = next(generator)

                # result.audio is numpy array, convert to bytes
                # Kokoro outputs float32 audio at 24kHz
                audio_array = result.audio

                # Convert to int16 PCM format
                audio_int16 = (audio_array * 32767).astype(np.int16)

                return audio_int16.tobytes()

            audio_data = await loop.run_in_executor(None, _generate)

            if output_path:
                # Save to file using soundfile
                import numpy as np
                import soundfile as sf

                output_path = Path(output_path)
                output_path.parent.mkdir(parents=True, exist_ok=True)

                # Convert bytes back to numpy for saving
                audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32767

                await loop.run_in_executor(
                    None,
                    lambda: sf.write(output_path, audio_array, 24000),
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
        if not self._ready or self._kmodel is None:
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
        if self._kmodel is not None:
            # Kokoro model cleanup
            self._kmodel = None
            self._pipelines.clear()
            self._ready = False
            logger.info("Kokoro TTS cleaned up")

    @property
    def is_ready(self) -> bool:
        """Check if TTS is ready."""
        return self._ready

    @property
    def available_voices(self) -> list[str]:
        """
        Get list of available voice identifiers.

        Scans the voices directory and returns all .pt voice files.
        """
        if not self._ready:
            return []

        voices_dir = self.model_path.parent / "voices" if self.model_path.is_file() else self.model_path / "voices"
        if not voices_dir.exists():
            return []

        # Scan for .pt voice files
        voice_files = voices_dir.glob("*.pt")
        return [voice_file.stem for voice_file in voice_files]

    async def get_voice_info(self, voice: str) -> dict[str, str]:
        """
        Get information about a specific voice.

        Args:
            voice: Voice identifier (without .pt extension)

        Returns:
            Dict with voice metadata

        Raises:
            TTSException: If voice not found
        """
        if not self._ready:
            raise ModelNotInitializedException("Kokoro TTS")

        voices_dir = self.model_path.parent / "voices" if self.model_path.is_file() else self.model_path / "voices"
        voice_path = voices_dir / f"{voice}.pt"

        if not voice_path.exists():
            raise TTSException(f"Voice '{voice}' not found at {voice_path}")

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
            language_code: Language code prefix (e.g., "af" for American English,
                          "zf" for Chinese female, "zm" for Chinese male)

        Returns:
            List of voice identifiers for the language
        """
        if not self._ready:
            return []

        all_voices = self.available_voices
        return [voice_id for voice_id in all_voices if voice_id.startswith(language_code)]
