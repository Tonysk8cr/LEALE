"""Issue 26: reproducible training (configurable seed) and an LSTM without the slow or narrow layers."""

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock, patch

from test_issue5 import load_app
from test_issue20 import FakeSequential
from test_issue20 import load as load_training


class TestSeedOption(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = load_app()

    def load(self, training):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "config.json").write_text(json.dumps({"training": training}), encoding="utf-8")
            return self.app.load_workspace(Path(temp))

    def test_config_sets_the_seed(self):
        for seed in (0, 7, 2**32 - 1):
            with self.subTest(seed=seed):
                self.assertEqual(self.load({"seed": seed}).seed, seed)

    def test_seed_defaults_to_42(self):
        self.assertEqual(self.load({}).seed, 42)

    def test_invalid_seeds_are_rejected_at_startup(self):
        for seed in (-1, 2**32, 1.5, "7", True, None):
            with self.subTest(seed=seed), self.assertRaisesRegex(ValueError, "training.seed"):
                self.load({"seed": seed})

    def test_training_receives_the_configured_seed(self):
        self.app.cmd_train_lstm_model(self.app.Context(seed=7))
        self.assertEqual(self.app.TrainingLSTM.call_args.kwargs["seed"], 7)

    def test_default_epochs_are_a_sane_maximum(self):
        self.assertLessEqual(self.app.Context.DEFAULT_EPOCHS, 500)


class TestTraining(unittest.TestCase):
    def setUp(self):
        FakeSequential.fail_fit = False
        self.module = load_training()
        self.trainer = self.module.TrainingLSTM(["HOLA", "ADIOS"], 1, 30, Path(), "model.keras", 10, 7)
        self.trainer.labeller.split_data.return_value = ([0], [0], ["test"], [0], [0], [[1, 0]])

    def train(self):
        with redirect_stdout(StringIO()):
            self.assertIsNotNone(self.trainer.option1(MagicMock()))

    def test_every_training_run_starts_from_the_seed(self):
        events = []
        self.module.keras.utils.set_random_seed.side_effect = events.append
        self.module.LSTM.side_effect = lambda *args, **kwargs: events.append("layer")
        with patch.object(FakeSequential, "fit", lambda *args, **kwargs: events.append("fit")):
            self.train()
            self.train()
        self.assertEqual(events, [7, "layer", "layer", "layer", "fit"] * 2)

    def test_lstm_layers_can_use_the_fast_gpu_kernel(self):
        self.train()
        for call in self.module.LSTM.call_args_list:
            self.assertFalse(call.kwargs.get("recurrent_dropout"))

    def test_no_hidden_layer_is_narrower_than_32(self):
        self.train()
        *hidden, output = (call.args[0] for call in self.module.Dense.call_args_list)
        self.assertEqual(output, 2)
        self.assertGreaterEqual(min(hidden), 32)


if __name__ == "__main__":
    unittest.main()
