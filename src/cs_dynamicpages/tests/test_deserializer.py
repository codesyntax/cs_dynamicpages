from cs_dynamicpages.deserializer import _resolve_related_target
from cs_dynamicpages.deserializer import _validate_related_image_targets
from cs_dynamicpages.deserializer import InlineEditWhitelistMixin
from cs_dynamicpages.testing import CS_DYNAMICPAGES_INTEGRATION_TESTING
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.restapi.exceptions import DeserializationError
from plone.uuid.interfaces import IUUID
from unittest.mock import patch
from zope.component import getUtility
from zope.intid.interfaces import IIntIds
from zope.publisher.browser import TestRequest as BrowserTestRequest

import unittest


class RecordingDeserializer:
    def __call__(
        self,
        validate_all=False,
        data=None,
        create=False,
        mask_validation_errors=True,
    ):
        return {
            "validate_all": validate_all,
            "data": data,
            "create": create,
            "mask_validation_errors": mask_validation_errors,
        }


class DummyInlineEditDeserializer(InlineEditWhitelistMixin, RecordingDeserializer):
    def __init__(self, context, request=None):
        self.context = context
        self.request = request or BrowserTestRequest()


class DeserializerIntegrationTest(unittest.TestCase):
    layer = CS_DYNAMICPAGES_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.folder = api.content.create(
            self.portal, "Folder", "deserializer-folder", title="Deserializer"
        )
        self.image = api.content.create(
            self.portal, "Image", "deserializer-image", title="Image"
        )
        self.nested_image = api.content.create(
            self.folder, "Image", "nested-image", title="Nested image"
        )
        self.doc = api.content.create(
            self.portal, "Document", "deserializer-doc", title="Document"
        )
        self.dpf = api.content.create(
            self.folder, "DynamicPageFolder", "rows", title="Rows"
        )
        self.row = api.content.create(self.dpf, "DynamicPageRow", "row", title="Row")
        self.row.row_type = "cs_dynamicpages-text-view"

    def test_resolve_related_target_supports_all_reference_formats(self):
        intids = getUtility(IIntIds)
        self.assertEqual(
            _resolve_related_target({"@id": self.image.absolute_url()}), self.image
        )
        self.assertEqual(_resolve_related_target(intids.getId(self.image)), self.image)
        self.assertEqual(_resolve_related_target(self.image.absolute_url()), self.image)
        self.assertEqual(
            _resolve_related_target("/deserializer-folder/nested-image"),
            self.nested_image,
        )
        self.assertEqual(_resolve_related_target(IUUID(self.image)), self.image)
        self.assertIsNone(_resolve_related_target("missing-uid"))
        self.assertIsNone(_resolve_related_target("/missing/path"))
        self.assertIsNone(_resolve_related_target(3.14))

    def test_resolve_related_target_handles_missing_intids_utility(self):
        with patch("cs_dynamicpages.deserializer.queryUtility", return_value=None):
            self.assertIsNone(_resolve_related_target(1))

    def test_validate_related_image_targets_accepts_valid_references(self):
        _validate_related_image_targets({})
        _validate_related_image_targets({"related_image": None})
        _validate_related_image_targets({"related_image": IUUID(self.image)})
        _validate_related_image_targets({
            "related_image": [
                self.image.absolute_url(),
                {"@id": self.nested_image.absolute_url()},
            ]
        })
        # Unknown references are left to the standard deserializer to report.
        _validate_related_image_targets({"related_image": "missing-uid"})

    def test_validate_related_image_targets_rejects_non_image_content(self):
        with self.assertRaises(DeserializationError) as cm:
            _validate_related_image_targets({"related_image": [IUUID(self.doc)]})
        self.assertIn("related_image", str(cm.exception))
        self.assertIn("Image", str(cm.exception))

    def test_mixin_reads_request_body_and_rejects_disallowed_fields(self):
        service = DummyInlineEditDeserializer(self.row)
        with (
            patch(
                "cs_dynamicpages.deserializer.json_body",
                return_value={"description": "Nope", "row_type": "other"},
            ),
            self.assertRaises(DeserializationError) as cm,
        ):
            service()
        self.assertIn("description, row_type", str(cm.exception))

    def test_mixin_explicit_data_skips_json_body_for_allowed_field(self):
        service = DummyInlineEditDeserializer(self.row)
        data = {"title": "Allowed title"}
        with patch("cs_dynamicpages.deserializer.json_body") as json_body:
            result = service(data=data, validate_all=True)
        json_body.assert_not_called()
        self.assertEqual(result["data"], data)
        self.assertTrue(result["validate_all"])
        self.assertFalse(result["create"])

    def test_mixin_skips_whitelist_for_create_and_non_dict_data(self):
        service = DummyInlineEditDeserializer(self.row)
        created = service(data={"description": "Creation data"}, create=True)
        self.assertEqual(created["data"], {"description": "Creation data"})
        self.assertTrue(created["create"])

        listed = service(data=[{"description": "Not a mapping"}])
        self.assertEqual(listed["data"], [{"description": "Not a mapping"}])
