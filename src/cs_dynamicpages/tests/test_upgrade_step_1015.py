from cs_dynamicpages.testing import INTEGRATION_TESTING
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.app.upgrade.utils import loadMigrationProfile
from plone.registry.interfaces import IRegistry
from zope.component import getUtility

import unittest


class UpgradeStep1015IntegrationTest(unittest.TestCase):
    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])

    def test_profile_registers_inline_edit_bundle(self):
        registry = getUtility(IRegistry)
        prefix = "plone.bundles/cs_dynamicpages.inline_edit"
        for key in list(registry.records):
            if key.startswith(prefix):
                del registry.records[key]
        self.assertFalse(any(key.startswith(prefix) for key in registry.records))

        loadMigrationProfile(
            self.portal,
            "profile-cs_dynamicpages.upgrades:1015",
        )

        self.assertTrue(any(key.startswith(prefix) for key in registry.records))
