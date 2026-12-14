import time
import unittest
from postoffice import PostOffice


class TestPostOffice(unittest.TestCase):
    def test_mailbox_allocation(self):
        po = PostOffice()
        mb_id = po.allocate_mailbox("alice")
        self.assertIsInstance(mb_id, str)
        self.assertTrue(len(mb_id) > 0)
        with self.assertRaises(ValueError):
            po.allocate_mailbox("alice")

    def test_deposit_and_pickup(self):
        po = PostOffice()
        po.allocate_mailbox("bob")
        msg_id = po.deposit("bob", "hello")
        msgs = po.list_messages("bob")
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0]["body"], "hello")
        picked = po.pickup("bob", msg_id)
        self.assertEqual(picked["body"], "hello")
        self.assertEqual(len(po.list_messages("bob")), 0)

    def test_ttl_expiry(self):
        po = PostOffice(default_ttl=1)
        po.allocate_mailbox("carol")
        msg_id = po.deposit("carol", "expire-me")
        time.sleep(1.1)
        with self.assertRaises(KeyError):
            po.pickup("carol", msg_id)

    def test_size_limits(self):
        po = PostOffice(max_message_size=10)
        po.allocate_mailbox("dave")
        with self.assertRaises(ValueError):
            po.deposit("dave", "x" * 20)
        msg_id = po.deposit("dave", "short")
        self.assertIsInstance(msg_id, str)


if __name__ == "__main__":
    unittest.main()
