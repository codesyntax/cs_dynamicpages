from cs_dynamicpages.testing import CS_DYNAMICPAGES_FUNCTIONAL_TESTING
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import SITE_OWNER_NAME
from plone.app.testing import SITE_OWNER_PASSWORD
from plone.app.testing import TEST_USER_ID
from plone.app.textfield.value import RichTextValue
from plone.restapi.testing import RelativeSession
from plone.uuid.interfaces import IUUID

import transaction
import unittest


class InlineEditRestFunctionalTest(unittest.TestCase):
    layer = CS_DYNAMICPAGES_FUNCTIONAL_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])

        self.folder = api.content.create(self.portal, "Folder", "inline-rest-folder")
        self.dpf = api.content.create(
            self.folder, "DynamicPageFolder", "rows", title="Rows"
        )
        self.row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "text-row",
            title="Text row",
        )
        self.row.row_type = "cs_dynamicpages-text-view"
        self.row.description = "Original description"
        self.row.link_url = ""
        self.row.link_text = ""
        self.row.image_position = "left"
        self.row.text = RichTextValue(
            raw="<p>Old raw</p>",
            mimeType="text/html",
            outputMimeType="text/x-html-safe",
        )
        self.features_row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "features-row",
            title="Features row",
        )
        self.features_row.row_type = "cs_dynamicpages-features-view"
        self.features_row.link_url = ""
        self.features_row.link_text = ""
        self.featured = api.content.create(
            self.features_row,
            "DynamicPageRowFeatured",
            "featured-1",
            title="Featured 1",
        )
        self.featured.link_url = ""
        self.featured.link_text = ""
        self.featured.image_position = "left"
        self.featured.text = RichTextValue(
            raw="<p>Old featured</p>",
            mimeType="text/html",
            outputMimeType="text/x-html-safe",
        )
        transaction.commit()

        self.api_session = RelativeSession(self.portal.absolute_url(), test=self)
        self.api_session.headers.update({"Accept": "application/json"})
        login_response = self.api_session.post(
            "/@login",
            json={"login": SITE_OWNER_NAME, "password": SITE_OWNER_PASSWORD},
        )
        self.assertEqual(login_response.status_code, 200)
        self.api_session.headers.update({
            "Authorization": "Bearer " + login_response.json()["token"]
        })

    def _fresh(self, path):
        transaction.begin()
        return self.portal.restrictedTraverse(path)

    def test_patch_allowed_row_fields_updates_raw_values(self):
        response = self.api_session.patch(
            self.row.absolute_url(),
            json={
                "title": "New title",
                "text": "<p>New raw <strong>HTML</strong></p>",
            },
        )
        self.assertEqual(response.status_code, 204)
        row = self._fresh("inline-rest-folder/rows/text-row")
        self.assertEqual(row.title, "New title")
        self.assertEqual(row.text.raw, "<p>New raw <strong>HTML</strong></p>")

    def test_patch_disallowed_inline_field_is_rejected(self):
        response = self.api_session.patch(
            self.row.absolute_url(),
            json={"description": "Should not be accepted"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("description", response.json()["error"]["message"])
        row = self._fresh("inline-rest-folder/rows/text-row")
        self.assertEqual(row.description, "Original description")

    def test_patch_disallowed_related_image_is_rejected(self):
        response = self.api_session.patch(
            self.row.absolute_url(),
            json={"related_image": []},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("related_image", response.json()["error"]["message"])

    def test_patch_row_type_is_rejected(self):
        response = self.api_session.patch(
            self.row.absolute_url(),
            json={"row_type": "cs_dynamicpages-featured-view"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("row_type", response.json()["error"]["message"])
        row = self._fresh("inline-rest-folder/rows/text-row")
        self.assertEqual(row.row_type, "cs_dynamicpages-text-view")

    def test_patch_allowed_layout_and_spacing_fields(self):
        response = self.api_session.patch(
            self.row.absolute_url(),
            json={
                "extra_class": "bg-light custom-class",
                "width": "col-md-8 offset-md-2",
                "padding_top": "pt-3",
                "padding_bottom": "pb-4",
                "margin_top": "mt-2",
                "margin_bottom": "mb-5",
            },
        )
        self.assertEqual(response.status_code, 204)
        row = self._fresh("inline-rest-folder/rows/text-row")
        self.assertEqual(row.extra_class, "bg-light custom-class")
        self.assertEqual(row.width, "col-md-8 offset-md-2")
        self.assertEqual(row.padding_top, "pt-3")
        self.assertEqual(row.padding_bottom, "pb-4")
        self.assertEqual(row.margin_top, "mt-2")
        self.assertEqual(row.margin_bottom, "mb-5")

    def test_patch_allowed_columns_and_fetchpriority_fields(self):
        response = self.api_session.patch(
            self.features_row.absolute_url(),
            json={
                "columns": "col-md-4",
                "fetchpriority_image": True,
            },
        )
        self.assertEqual(response.status_code, 204)
        row = self._fresh("inline-rest-folder/rows/features-row")
        self.assertEqual(row.columns, "col-md-4")
        self.assertTrue(row.fetchpriority_image)

    def test_patch_query_columns_row_allows_query(self):
        row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "query-row",
            title="Query row",
        )
        row.row_type = "cs_dynamicpages-query-columns-view"
        transaction.commit()
        query = [
            {
                "i": "portal_type",
                "o": "plone.app.querystring.operation.selection.any",
                "v": ["Document"],
            }
        ]
        response = self.api_session.patch(
            row.absolute_url(),
            json={"query": query, "sort_on": "created", "limit": 25},
        )
        self.assertEqual(response.status_code, 204)
        fresh = self._fresh("inline-rest-folder/rows/query-row")
        self.assertEqual(fresh.query, query)
        self.assertEqual(fresh.sort_on, "created")
        self.assertEqual(fresh.limit, 25)

    def test_patch_disallowed_query_field_is_rejected(self):
        response = self.api_session.patch(
            self.row.absolute_url(),
            json={"query": []},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("query", response.json()["error"]["message"])

    def test_patch_featured_fields_and_related_image(self):
        image = api.content.create(
            self.portal, "Image", "inline-rest-image", title="Inline image"
        )
        transaction.commit()
        image_uid = IUUID(image)

        response = self.api_session.patch(
            self.featured.absolute_url(),
            json={
                "title": "Featured updated",
                "description": "Featured description",
                "text": "<p>Featured raw</p>",
                "link_text": "Read more",
                "link_url": "/more",
                "related_image": [image_uid],
                "image_position": "right",
            },
        )
        self.assertEqual(response.status_code, 204)
        featured = self._fresh("inline-rest-folder/rows/features-row/featured-1")
        self.assertEqual(featured.title, "Featured updated")
        self.assertEqual(featured.description, "Featured description")
        self.assertEqual(featured.text.raw, "<p>Featured raw</p>")
        self.assertEqual(featured.link_text, "Read more")
        self.assertEqual(featured.link_url, "/more")
        self.assertEqual(featured.image_position, "right")
        self.assertEqual(featured.related_image[0].to_object.UID(), image_uid)

    def test_patch_featured_standard_behavior_fields(self):
        response = self.api_session.patch(
            self.featured.absolute_url(),
            json={
                "exclude_from_nav": True,
                "subjects": ["tag-one", "tag-two"],
                "rights": "Some rights",
            },
        )
        self.assertEqual(response.status_code, 204)
        featured = self._fresh("inline-rest-folder/rows/features-row/featured-1")
        from plone.app.dexterity.behaviors.exclfromnav import IExcludeFromNavigation
        from plone.app.dexterity.behaviors.metadata import ICategorization
        from plone.app.dexterity.behaviors.metadata import IOwnership

        self.assertTrue(IExcludeFromNavigation(featured).exclude_from_nav)
        self.assertEqual(
            tuple(ICategorization(featured).subjects), ("tag-one", "tag-two")
        )
        self.assertEqual(IOwnership(featured).rights, "Some rights")

    def test_patch_featured_rejects_non_image_related_image(self):
        doc = api.content.create(
            self.portal, "Document", "inline-rest-document", title="Not an image"
        )
        transaction.commit()
        response = self.api_session.patch(
            self.featured.absolute_url(),
            json={"related_image": [IUUID(doc)]},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("related_image", response.json()["error"]["message"])

    def test_patch_related_image_respects_max_length(self):
        image1 = api.content.create(
            self.portal, "Image", "inline-rest-image-1", title="Image 1"
        )
        image2 = api.content.create(
            self.portal, "Image", "inline-rest-image-2", title="Image 2"
        )
        transaction.commit()
        response = self.api_session.patch(
            self.featured.absolute_url(),
            json={"related_image": [IUUID(image1), IUUID(image2)]},
        )
        self.assertEqual(response.status_code, 400)

    def test_ordering_patch_on_row_is_not_blocked(self):
        api.content.create(
            self.features_row,
            "DynamicPageRowFeatured",
            "featured-2",
            title="Featured 2",
        )
        transaction.commit()
        response = self.api_session.patch(
            self.features_row.absolute_url(),
            json={"ordering": {"obj_id": "featured-2", "delta": -1}},
        )
        self.assertEqual(response.status_code, 204)
        row = self._fresh("inline-rest-folder/rows/features-row")
        self.assertEqual(row.objectIds(), ["featured-2", "featured-1"])
