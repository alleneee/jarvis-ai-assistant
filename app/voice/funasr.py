"""
FunASR Implementation.

ASR implementation using Alibaba's FunASR (SenseVoice) model.
Optimized for Chinese and English speech recognition.
Uses official recommended inference pattern with rich_transcription_postprocess.
"""

import asyncio
import logging
from collections.abc import AsyncIterator
from pathlib import Path

from app.voice.exceptions import ASRException, ModelNotInitializedException

logger = logging.getLogger(__name__)


class FunASRImplementation:
    """
    FunASR-based ASR implementation.

    Uses Alibaba's SenseVoice model with official recommended inference pattern.
    Supports any audio format and duration via FunASR's built-in processing.
    """

    def __init__(
        self,
        model_dir: str | Path,
        device: str = "cpu",
        vad_max_single_segment_time: int = 30000,
        batch_size_s: int = 60,
        merge_vad: bool = True,
        merge_length_s: int = 15,
    ):
        """
        Initialize FunASR implementation.

        Args:
            model_dir: Path to SenseVoice model directory
            device: Device to run model on ("cpu", "cuda:0", or "mps")
                   Note: MPS (Apple Silicon) may not be supported by FunASR
            vad_max_single_segment_time: Max single segment time for VAD (ms)
            batch_size_s: Batch size in seconds for long audio processing
            merge_vad: Whether to merge VAD segments
            merge_length_s: Length threshold for merging segments (seconds)
        """
        self.model_dir = Path(model_dir)

        # 智能设备选择 (优先级: CUDA > CPU)
        # 注意: FunASR 可能不支持 MPS, 如果用户指定 mps 则尝试使用
        if device == "auto":
            import torch

            if torch.cuda.is_available():
                self.device = "cuda"
                logger.info("FunASR: CUDA GPU detected, using CUDA acceleration")
            else:
                # FunASR 对 MPS 支持不确定, 默认使用 CPU
                self.device = "cpu"
                logger.info("FunASR: Using CPU (MPS support uncertain for FunASR)")
        else:
            self.device = device
            if device == "mps":
                logger.warning(
                    "FunASR MPS support is experimental. "
                    "If errors occur, please use device='cpu' or 'cuda'"
                )

        self.vad_max_single_segment_time = vad_max_single_segment_time
        self.batch_size_s = batch_size_s
        self.merge_vad = merge_vad
        self.merge_length_s = merge_length_s

        self._model = None
        self._ready = False

        self._supported_langs = [
            "zh",  # Chinese
            "en",  # English
            "ja",  # Japanese
            "ko",  # Korean
            "yue",  # Cantonese
            "auto",  # Auto-detect
        ]

    async def initialize(self) -> None:
        """Initialize FunASR model with official recommended configuration."""
        try:
            # Import here to avoid loading heavy dependencies at module level
            from funasr import AutoModel

            logger.info(f"Initializing FunASR model from {self.model_dir}")

            # Run model loading in executor to avoid blocking event loop
            # Using official recommended parameters
            loop = asyncio.get_event_loop()
            self._model = await loop.run_in_executor(
                None,
                lambda: AutoModel(
                    model=str(self.model_dir),
                    trust_remote_code=True,  # Official recommendation
                    vad_kwargs={"max_single_segment_time": self.vad_max_single_segment_time},
                    device=self.device,
                    disable_pbar=True,  # Disable progress bar for cleaner logs
                ),
            )

            self._ready = True
            logger.info("FunASR model initialized successfully with VAD support")

        except ImportError as e:
            raise ASRException(f"FunASR library not installed: {e}") from e
        except Exception as e:
            raise ASRException(f"Failed to initialize FunASR model: {e}") from e

    async def transcribe(
        self,
        audio_data: bytes | Path,
        language: str | None = None,
        **kwargs,
    ) -> str:
        """
        Transcribe audio to text using FunASR official recommended pattern.

        Supports any audio format and duration. FunASR handles format conversion
        and long audio processing automatically.

        Args:
            audio_data: Audio bytes or file path (any format supported by ffmpeg)
            language: Language code ("zh", "en", "ja", "ko", "yue", "auto")
                     Default: "auto" for automatic language detection
            **kwargs: Additional parameters:
                - use_itn: Use Inverse Text Normalization (default: True)
                - hotwords: List of hotwords for better recognition
                - batch_size_s: Override default batch size in seconds
                - merge_vad: Override default VAD merging behavior
                - merge_length_s: Override default merge length

        Returns:
            Transcribed text with rich formatting (timestamps, emotions removed)

        Raises:
            ModelNotInitializedException: If model not initialized
            ASRException: If transcription fails
        """
        if not self._ready or self._model is None:
            raise ModelNotInitializedException("FunASR")

        temp_path = None
        try:
            # Handle bytes input - save to temporary file
            # FunASR can read any audio format via ffmpeg
            if isinstance(audio_data, bytes):
                temp_path = await self._save_audio_bytes(audio_data)
                audio_path = temp_path
            else:
                audio_path = Path(audio_data)

            if not audio_path.exists():
                raise ASRException(f"Audio file not found: {audio_path}")

            # Prepare inference parameters using official recommendation
            inference_kwargs = {
                "input": str(audio_path),
                "cache": {},  # Empty cache for each inference
                "language": language or "auto",
                "use_itn": kwargs.get("use_itn", True),  # Inverse Text Normalization
                "batch_size_s": kwargs.get("batch_size_s", self.batch_size_s),
                "merge_vad": kwargs.get("merge_vad", self.merge_vad),
                "merge_length_s": kwargs.get("merge_length_s", self.merge_length_s),
            }

            # Add hotwords if provided
            if "hotwords" in kwargs:
                inference_kwargs["hotwords"] = kwargs["hotwords"]

            # Run inference in executor (official pattern)
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: self._model.generate(**inference_kwargs),
            )

            # Validate result
            if not result:
                logger.warning("FunASR returned empty result")
                return ""

            if not isinstance(result, list):
                logger.warning(f"FunASR returned unexpected type: {type(result)}")
                return ""

            if len(result) == 0:
                logger.warning("FunASR result list is empty")
                return ""

            # Extract text from first result
            first_result = result[0]
            if not isinstance(first_result, dict):
                logger.warning(f"FunASR result item is not dict: {type(first_result)}")
                return ""

            raw_text = first_result.get("text", "")
            if not raw_text:
                logger.warning("FunASR 'text' field is empty or missing")
                return ""

            # Apply rich transcription postprocessing (official recommendation)
            try:
                from funasr.utils.postprocess_utils import rich_transcription_postprocess

                text = rich_transcription_postprocess(raw_text)
                logger.debug(f"FunASR transcription (processed): {text[:100]}...")
            except ImportError:
                # Fallback if postprocess_utils not available
                logger.warning("rich_transcription_postprocess not available, using raw text")
                text = raw_text
                logger.debug(f"FunASR transcription (raw): {text[:100]}...")

            return text.strip()

        except Exception as e:
            raise ASRException(f"Transcription failed: {e}") from e
        finally:
            # Clean up temporary file if created
            if temp_path and temp_path.exists():
                try:
                    temp_path.unlink()
                    logger.debug(f"Cleaned up temp file: {temp_path}")
                except Exception as cleanup_error:
                    logger.warning(f"Failed to cleanup temp file: {cleanup_error}")

    async def transcribe_stream(
        self,
        audio_stream: AsyncIterator[bytes],
        language: str | None = None,
        **kwargs,
    ) -> str:
        """
        Transcribe streaming audio.

        Note: FunASR doesn't natively support streaming, so we accumulate
        chunks and transcribe the complete audio.

        Args:
            audio_stream: Async iterator of audio chunks
            language: Language code
            **kwargs: Additional parameters

        Returns:
            Transcribed text

        Raises:
            ASRException: If transcription fails
        """
        try:
            # Accumulate audio chunks
            chunks = []
            async for chunk in audio_stream:
                chunks.append(chunk)

            if not chunks:
                return ""

            # Combine chunks and transcribe
            audio_data = b"".join(chunks)
            return await self.transcribe(audio_data, language, **kwargs)

        except Exception as e:
            raise ASRException(f"Stream transcription failed: {e}") from e

    async def cleanup(self) -> None:
        """Clean up FunASR resources."""
        if self._model is not None:
            # FunASR AutoModel doesn't have explicit cleanup
            # Just clear the reference
            self._model = None
            self._ready = False
            logger.info("FunASR model cleaned up")

    @property
    def is_ready(self) -> bool:
        """Check if model is ready."""
        return self._ready

    @property
    def supported_languages(self) -> list[str]:
        """Get supported language codes."""
        return self._supported_langs.copy()

    async def _save_audio_bytes(self, audio_bytes: bytes) -> Path:
        """
        Save audio bytes to temporary file.

        Note: FunASR supports any audio format via ffmpeg, so we save as raw
        binary and let FunASR handle format detection and conversion.

        Args:
            audio_bytes: Audio bytes in any format

        Returns:
            Path to temporary audio file
        """
        try:
            import tempfile

            # Create temp file with generic audio extension
            # FunASR will auto-detect format via ffmpeg
            with tempfile.NamedTemporaryFile(suffix=".audio", delete=False) as temp_file:
                temp_file.write(audio_bytes)
                temp_path = Path(temp_file.name)

            logger.debug(f"Saved {len(audio_bytes)} bytes to temp file: {temp_path}")
            return temp_path

        except Exception as e:
            raise ASRException(f"Failed to save audio bytes: {e}") from e
