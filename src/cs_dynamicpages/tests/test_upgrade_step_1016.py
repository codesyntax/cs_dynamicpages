from cs_dynamicpages.testing import INTEGRATION_TESTING
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.app.upgrade.utils import loadMigrationProfile
from plone.registry.interfaces import IRegistry
from zope.component import getUtility

import unittest


class UpgradeStep1016IntegrationTest(unittest.TestCase):
    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])

    def test_profile_registers_viewport_preview_bundle(self):
        registry = getUtility(IRegistry)
        prefix = "plone.bundles/cs_dynamicpages.viewport_preview"
        for key in list(registry.records):
            if key.startswith(prefix):
                del registry.records[key]
        self.assertFalse(any(key.startswith(prefix) for key in registry.records))

        loadMigrationProfile(
            self.portal,
            "profile-cs_dynamicpages.upgrades:1016",
        )

        self.assertTrue(any(key.startswith(prefix) for key in registry.records))
        self.assertEqual(
            registry.records[prefix + ".jscompilation"].value,
            "++plone++cs_dynamicpages.edit/viewport-preview.js",
        )
        self.assertEqual(
            registry.records[prefix + ".csscompilation"].value,
            "++plone++cs_dynamicpages.edit/viewport-preview.css",
        )
