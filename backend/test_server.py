"""Unit tests for CarsonAI backend input validation."""
import unittest

from server import validate_chat_payload


class ValidateChatPayloadTests(unittest.TestCase):
    def test_valid_payload_is_normalized(self):
        model, messages = validate_chat_payload({
            "model": "qwen2.5:3b",
            "messages": [{"role": "user", "content": "Hello"}],
        })
        self.assertEqual(model, "qwen2.5:3b")
        self.assertEqual(messages, [{"role": "user", "content": "Hello"}])

    def test_rejects_non_object(self):
        with self.assertRaises(ValueError):
            validate_chat_payload([])

    def test_rejects_invalid_model(self):
        with self.assertRaises(ValueError):
            validate_chat_payload({
                "model": "../unexpected",
                "messages": [{"role": "user", "content": "Hello"}],
            })

    def test_rejects_unsupported_role(self):
        with self.assertRaises(ValueError):
            validate_chat_payload({
                "model": "qwen2.5:3b",
                "messages": [{"role": "tool", "content": "Hello"}],
            })

    def test_rejects_empty_message(self):
        with self.assertRaises(ValueError):
            validate_chat_payload({
                "model": "qwen2.5:3b",
                "messages": [{"role": "user", "content": "  "}],
            })

    def test_rejects_too_many_messages(self):
        with self.assertRaises(ValueError):
            validate_chat_payload({
                "model": "qwen2.5:3b",
                "messages": [{"role": "user", "content": "x"}] * 51,
            })


if __name__ == "__main__":
    unittest.main()
