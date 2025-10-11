"""
Edge TTS Implementation.

TTS implementation using Microsoft Edge's text-to-speech service.
Free, high-quality, and supports multiple languages and voices.
"""

import logging
from collections.abc import AsyncIterator
from pathlib import Path

import edge_tts

from app.voice.exceptions import ModelNotInitializedException, TTSException

logger = logging.getLogger(__name__)


class EdgeTTSImplementation:
    """
    Edge TTS-based speech synthesis.

    Uses Microsoft Edge's online TTS service with support for
    230+ neural voices across 120+ languages.
    """

    def __init__(
        self,
        default_voice: str = "zh-CN-XiaoxiaoNeural",
        rate: str = "+0%",
        volume: str = "+0%",
        pitch: str = "+0Hz",
    ):
        """
        Initialize Edge TTS.

        Args:
            default_voice: Default voice identifier
            rate: Speech rate adjustment (e.g., "+10%", "-20%")
            volume: Volume adjustment (e.g., "+10%", "-20%")
            pitch: Pitch adjustment (e.g., "+5Hz", "-10Hz")
        """
        self.default_voice = default_voice
        self.rate = rate
        self.volume = volume
        self.pitch = pitch

        self._voices_cache: list[dict] | None = None
        self._ready = False

    async def initialize(self) -> None:
        """Initialize Edge TTS (fetch available voices)."""
        try:
            logger.info("Initializing Edge TTS")

            # Fetch available voices
            self._voices_cache = await edge_tts.list_voices()

            # Validate default voice
            if not any(v["Name"] == self.default_voice for v in self._voices_cache):
                logger.warning(
                    f"Default voice '{self.default_voice}' not found. Using first available voice."
                )
                if self._voices_cache:
                    self.default_voice = self._voices_cache[0]["Name"]

            self._ready = True
            logger.info(f"Edge TTS initialized with {len(self._voices_cache)} voices available")

        except Exception as e:
            raise TTSException(f"Failed to initialize Edge TTS: {e}") from e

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
            **kwargs: Additional parameters (rate, volume, pitch)

        Returns:
            Audio bytes if output_path is None, otherwise Path

        Raises:
            TTSException: If synthesis fails
        """
        if not self._ready:
            raise ModelNotInitializedException("Edge TTS")

        if not text or not text.strip():
            raise TTSException("Text cannot be empty")

        try:
            voice_name = voice or self.default_voice
            rate = kwargs.get("rate", self.rate)
            volume = kwargs.get("volume", self.volume)
            pitch = kwargs.get("pitch", self.pitch)

            # Create communicate object
            communicate = edge_tts.Communicate(
                text=text,
                voice=voice_name,
                rate=rate,
                volume=volume,
                pitch=pitch,
            )

            if output_path:
                # Save to file
                output_path = Path(output_path)
                output_path.parent.mkdir(parents=True, exist_ok=True)

                await communicate.save(str(output_path))
                logger.debug(f"Audio saved to {output_path}")
                return output_path

            else:
                # Return bytes
                audio_data = b""
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        audio_data += chunk["data"]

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

        Args:
            text: Text to synthesize
            voice: Voice identifier
            **kwargs: Additional parameters

        Yields:
            Audio chunk bytes

        Raises:
            TTSException: If synthesis fails
        """
        if not self._ready:
            raise ModelNotInitializedException("Edge TTS")

        if not text or not text.strip():
            raise TTSException("Text cannot be empty")

        try:
            voice_name = voice or self.default_voice
            rate = kwargs.get("rate", self.rate)
            volume = kwargs.get("volume", self.volume)
            pitch = kwargs.get("pitch", self.pitch)

            communicate = edge_tts.Communicate(
                text=text,
                voice=voice_name,
                rate=rate,
                volume=volume,
                pitch=pitch,
            )

            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    yield chunk["data"]

        except Exception as e:
            raise TTSException(f"Stream synthesis failed: {e}") from e

    async def cleanup(self) -> None:
        """Clean up Edge TTS resources."""
        # Edge TTS doesn't require explicit cleanup
        self._voices_cache = None
        self._ready = False
        logger.info("Edge TTS cleaned up")

    @property
    def is_ready(self) -> bool:
        """Check if TTS is ready."""
        return self._ready

    @property
    def available_voices(self) -> list[str]:
        """Get list of available voice identifiers."""
        if self._voices_cache is None:
            return []
        return [voice["Name"] for voice in self._voices_cache]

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
        if not self._ready or self._voices_cache is None:
            raise ModelNotInitializedException("Edge TTS")

        for v in self._voices_cache:
            if v["Name"] == voice:
                return {
                    "name": v["Name"],
                    "short_name": v["ShortName"],
                    "gender": v["Gender"],
                    "locale": v["Locale"],
                    "language": v["Locale"].split("-")[0],
                }

        raise TTSException(f"Voice '{voice}' not found")

    def get_voices_by_language(self, language_code: str) -> list[str]:
        """
        Get voices for a specific language.

        Args:
            language_code: Language code (e.g., "zh", "en", "ja")

        Returns:
            List of voice identifiers for the language
        """
        if not self._ready or self._voices_cache is None:
            return []

        return [
            voice["Name"]
            for voice in self._voices_cache
            if voice["Locale"].startswith(language_code)
        ]
