"""
Silero VAD Implementation.

VAD implementation using Silero VAD model for robust speech detection.
"""

import asyncio
import logging

import numpy as np

from app.voice.exceptions import ModelNotInitializedException, VADException

logger = logging.getLogger(__name__)


class SileroVADImplementation:
    """
    Silero VAD-based voice activity detection.

    Lightweight, fast, and accurate VAD using Silero's pre-trained model.
    """

    def __init__(
        self,
        threshold: float = 0.5,
        min_silence_duration_ms: int = 300,
        speech_pad_ms: int = 30,
    ):
        """
        Initialize Silero VAD.

        Args:
            threshold: Speech detection threshold (0.0-1.0)
            min_silence_duration_ms: Minimum silence duration to split speech
            speech_pad_ms: Padding around speech segments
        """
        self._threshold = threshold
        self.min_silence_duration_ms = min_silence_duration_ms
        self.speech_pad_ms = speech_pad_ms

        self._model = None
        self._iterator = None
        self._ready = False

    async def initialize(self) -> None:
        """Initialize Silero VAD model."""
        try:
            # Import here to avoid loading at module level
            from silero_vad import VADIterator, load_silero_vad

            logger.info("Initializing Silero VAD model")

            # Load model in executor
            loop = asyncio.get_event_loop()
            self._model = await loop.run_in_executor(None, load_silero_vad)

            # Create VAD iterator for streaming
            self._iterator = VADIterator(
                self._model,
                threshold=self._threshold,
                min_silence_duration_ms=self.min_silence_duration_ms,
                speech_pad_ms=self.speech_pad_ms,
            )

            self._ready = True
            logger.info("Silero VAD initialized successfully")

        except ImportError as e:
            raise VADException(f"silero-vad library not installed: {e}") from e
        except Exception as e:
            raise VADException(f"Failed to initialize Silero VAD: {e}") from e

    async def is_speech(
        self,
        audio_chunk: bytes,
        sample_rate: int = 16000,
        **kwargs,
    ) -> bool:
        """
        Detect if audio chunk contains speech.

        Args:
            audio_chunk: Audio data bytes (16-bit PCM)
            sample_rate: Sample rate in Hz
            **kwargs: Additional parameters

        Returns:
            True if speech detected

        Raises:
            ModelNotInitializedException: If model not initialized
            VADException: If detection fails
        """
        if not self._ready or self._model is None:
            raise ModelNotInitializedException("Silero VAD")

        try:
            # Convert bytes to numpy array
            audio_array = np.frombuffer(audio_chunk, dtype=np.int16).astype(np.float32) / 32768.0

            # Convert to torch tensor
            import torch

            audio_tensor = torch.from_numpy(audio_array)

            # Run inference in executor
            loop = asyncio.get_event_loop()
            speech_prob = await loop.run_in_executor(
                None,
                lambda: self._model(audio_tensor, sample_rate).item(),
            )

            is_speech = speech_prob > self._threshold
            logger.debug(f"VAD probability: {speech_prob:.3f}, is_speech: {is_speech}")

            return is_speech

        except Exception as e:
            raise VADException(f"Speech detection failed: {e}") from e

    async def detect_boundaries(
        self,
        audio_data: bytes,
        sample_rate: int = 16000,
        **kwargs,
    ) -> list[tuple[float, float]]:
        """
        Detect speech segment boundaries.

        Args:
            audio_data: Complete audio data bytes
            sample_rate: Sample rate in Hz
            **kwargs: Additional parameters

        Returns:
            List of (start_time, end_time) in seconds

        Raises:
            VADException: If detection fails
        """
        if not self._ready or self._iterator is None:
            raise ModelNotInitializedException("Silero VAD")

        try:
            # Reset iterator state
            self.reset_state()

            # Convert to numpy array
            audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0

            # Process audio in chunks
            chunk_size = 512  # 32ms at 16kHz
            boundaries = []

            for i in range(0, len(audio_array), chunk_size):
                chunk = audio_array[i : i + chunk_size]

                # Run detection
                speech_dict = self._iterator(chunk, return_seconds=True)

                if speech_dict:
                    # Speech segment detected
                    start = speech_dict.get("start", 0.0)
                    end = speech_dict.get("end", 0.0)
                    boundaries.append((start, end))

            logger.debug(f"Detected {len(boundaries)} speech segments")
            return boundaries

        except Exception as e:
            raise VADException(f"Boundary detection failed: {e}") from e

    def reset_state(self) -> None:
        """Reset VAD internal state."""
        if self._iterator is not None:
            self._iterator.reset_states()
            logger.debug("VAD state reset")

    async def cleanup(self) -> None:
        """Clean up VAD resources."""
        if self._model is not None:
            self._model = None
            self._iterator = None
            self._ready = False
            logger.info("Silero VAD cleaned up")

    @property
    def is_ready(self) -> bool:
        """Check if VAD is ready."""
        return self._ready

    @property
    def threshold(self) -> float:
        """Get current threshold."""
        return self._threshold

    @threshold.setter
    def threshold(self, value: float) -> None:
        """Set speech detection threshold."""
        if not 0.0 <= value <= 1.0:
            raise ValueError("Threshold must be between 0.0 and 1.0")

        self._threshold = value

        # Update iterator threshold if initialized
        if self._iterator is not None:
            self._iterator.threshold = value

        logger.info(f"VAD threshold updated to {value}")
