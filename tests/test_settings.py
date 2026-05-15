# Code produced by Thomas Serdioukov.

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from regulated_document_agent.settings import load_dotenv


class SettingsTests(unittest.TestCase):
    def test_load_dotenv_reads_values_without_overriding_existing_environment(self):
        original_value = os.environ.get("AGENT_PROVIDER")
        os.environ["AGENT_PROVIDER"] = "local"
        try:
            env_file = Path(tempfile.gettempdir()) / "regulated-agent-settings-test.env"
            env_file.write_text(
                "\n".join(
                    [
                        "AGENT_PROVIDER=openai",
                        "OPENAI_EXTRACTION_MODEL=gpt-5.4-mini-2026-03-17",
                        "IGNORED_LINE",
                    ]
                ),
                encoding="utf-8",
            )

            load_dotenv(env_file)

            self.assertEqual(os.environ["AGENT_PROVIDER"], "local")
            self.assertEqual(os.environ["OPENAI_EXTRACTION_MODEL"], "gpt-5.4-mini-2026-03-17")
        finally:
            if original_value is None:
                os.environ.pop("AGENT_PROVIDER", None)
            else:
                os.environ["AGENT_PROVIDER"] = original_value
            os.environ.pop("OPENAI_EXTRACTION_MODEL", None)


if __name__ == "__main__":
    unittest.main()
