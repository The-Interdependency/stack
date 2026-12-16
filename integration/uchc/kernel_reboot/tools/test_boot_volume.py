"""Exercise host promotion failures independently of the full QEMU qualification."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import boot_volume


class BootVolumeTransaction(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.volume = self.root / 'boot.disk'
        self.before = b'active boot medium'
        self.volume.write_bytes(self.before)
        self.arch = 'aarch64'
        self.grant = {'arch': self.arch, 'volume_sha256': boot_volume.digest(self.volume),
                      'candidate_sha256': 'a' * 64}
        self.args = (self.arch, self.volume, *[self.root / s for s in
                     ('first', 'initial.json', 'initrd', 'guest.disk', 'warm.log')])

    def test_refuses_missing_wrong_architecture_or_stale_grant(self):
        grants = [None, {}, dict(self.grant, arch='x86_64'),
                  dict(self.grant, volume_sha256='0' * 64)]
        for grant in grants:
            with self.subTest(grant=grant), self.assertRaises(ValueError):
                boot_volume.promote(*self.args, grant)
            self.assertEqual(self.volume.read_bytes(), self.before)

    def test_cli_grant_has_a_host_controlled_file_identity(self):
        path = self.root / 'grant.json'
        path.write_text(json.dumps(self.grant))
        path.chmod(0o600)
        self.assertEqual(boot_volume.read_operator_grant(path), self.grant)
        path.chmod(0o666)
        with self.assertRaises(ValueError):
            boot_volume.read_operator_grant(path)
        path.chmod(0o600)
        link = self.root / 'redirected'
        link.symlink_to(path)
        with self.assertRaises(OSError):
            boot_volume.read_operator_grant(link)

    def test_provision_cannot_replace_existing_boot_default(self):
        with self.assertRaises(FileExistsError):
            boot_volume.provision(*self.args[:5])
        self.assertEqual(self.volume.read_bytes(), self.before)

    def test_failed_publication_keeps_existing_default_and_cleans_staging(self):
        with self.assertRaises(OSError), boot_volume.transaction(self.volume) as (temp, parent):
            image = temp / 'volume'
            image.write_bytes(b'prepared successor')
            with patch.object(boot_volume.os, 'replace', side_effect=OSError('rename failed')):
                boot_volume.publish(self.arch, self.volume, image, parent, 'a' * 64, create=False)
        self.assertEqual(list(self.root.iterdir()), [self.volume])
        self.assertEqual(self.volume.read_bytes(), self.before)

    def test_retry_after_publication_preserves_the_installed_volume(self):
        with boot_volume.transaction(self.volume) as (temp, parent):
            image = temp / 'volume'
            image.write_bytes(b'installed successor')
            boot_volume.publish(self.arch, self.volume, image, parent, 'a' * 64, create=False)
        with self.assertRaisesRegex(ValueError, 'stale'):
            boot_volume.promote(*self.args, self.grant)
        self.assertEqual(self.volume.read_bytes(), b'installed successor')


if __name__ == '__main__':
    unittest.main()
