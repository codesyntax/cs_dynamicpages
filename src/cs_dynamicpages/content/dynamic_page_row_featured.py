from cs_dynamicpages.utils import absolute_target_url
from logging import getLogger
from plone import api
from plone.app.contenttypes.utils import replace_link_variables_by_paths
from plone.dexterity.content import Item
from plone.supermodel import model
from zope.interface import implementer


log = getLogger(__name__)


class IDynamicPageRowFeatured(model.Schema):
    """Marker interface and Dexterity Python Schema for DynamicPageRowFeatured"""


@implementer(IDynamicPageRowFeatured)
class DynamicPageRowFeatured(Item):
    """Content-type class for IDynamicPageRowFeatured"""

    def review_state(self):
        return api.content.get_state(obj=self)

    def related_image_object(self):
        related_image = self.related_image
        if related_image:
            return related_image[0].to_object
        return None

    def url(self):
        """Returns the url with link variables replaced.

        `link_url` comes from user input, so a malformed or unresolvable
        value must not break the rendering of the row: log it and fall
        back to an empty url.
        """
        if not self.link_url:
            return ""
        try:
            url = replace_link_variables_by_paths(self, self.link_url.strip())
            return absolute_target_url(url)
        except (AttributeError, LookupError, TypeError, ValueError):
            # LookupError covers traversal failures (e.g. a missing
            # @@plone_portal_state) and unresolved uid lookups.
            log.warning(
                "Could not resolve link_url %r for %s",
                self.link_url,
                self.absolute_url(),
                exc_info=True,
            )
            return ""
