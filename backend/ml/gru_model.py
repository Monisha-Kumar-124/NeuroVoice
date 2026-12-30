"""Optional TensorFlow/Keras GRU sequence classifier wrapper.

The default NeuroVoice pipeline uses Random Forest (scikit-learn) and does NOT
require TensorFlow. Install ``tensorflow`` from ``requirements-optional.txt``
only if you explicitly wish to experiment with GRU-based EEG sequence modeling.
"""

from __future__ import annotations

try:
    import tensorflow as tf  # type: ignore  # noqa: F401
    from tensorflow.keras import Sequential  # type: ignore
    from tensorflow.keras.layers import Dense, Dropout, GRU, Input  # type: ignore

    _TF_AVAILABLE = True
except ImportError:
    _TF_AVAILABLE = False


class GRUIntentClassifier:
    """Optional GRU sequence classifier over windowed EEG feature sequences."""

    def __init__(self, n_timesteps: int, n_features: int, n_classes: int):
        self.n_timesteps = int(n_timesteps)
        self.n_features = int(n_features)
        self.n_classes = int(n_classes)
        self.model = None

    @staticmethod
    def is_available() -> bool:
        return _TF_AVAILABLE

    def build(self, hidden_units: int = 64, dropout: float = 0.25):
        if not _TF_AVAILABLE:
            raise ImportError(
                "TensorFlow is not installed. Install optional dependencies from "
                "backend/requirements-optional.txt to use GRUIntentClassifier."
            )
        self.model = Sequential(
            [
                Input(shape=(self.n_timesteps, self.n_features)),
                GRU(hidden_units, return_sequences=False),
                Dropout(dropout),
                Dense(32, activation="relu"),
                Dense(self.n_classes, activation="softmax"),
            ]
        )
        self.model.compile(
            optimizer="adam",
            loss="sparse_categorical_crossentropy",
            metrics=["accuracy"],
        )
        return self.model

    def fit(self, X_seq, y_int, epochs: int = 20, batch_size: int = 16, validation_split: float = 0.2):
        if self.model is None:
            self.build()
        return self.model.fit(
            X_seq,
            y_int,
            epochs=epochs,
            batch_size=batch_size,
            validation_split=validation_split,
            verbose=0,
        )

    def predict_proba(self, X_seq):
        if self.model is None:
            raise RuntimeError("GRU model has not been built or trained yet.")
        return self.model.predict(X_seq, verbose=0)
