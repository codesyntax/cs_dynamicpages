from Acquisition import aq_parent
from cs_dynamicpages import logger


def _get_content_showing_item(obj):
    """Return the content item that shows the given row/featured item."""
    parent = aq_parent(obj)

    # DynamicPageRowFeatured items live inside a DynamicPageRow, so we need to
    # climb one more level to reach the DynamicPageFolder.
    if getattr(parent, "portal_type", None) == "DynamicPageRow":
        parent = aq_parent(parent)

    if getattr(parent, "portal_type", None) == "DynamicPageFolder":
        return aq_parent(parent)

    return None


def handler(obj, event):
    """When modifying a DynamicPageRow or a DynamicPageRowFeatured, we need to
    index the contents of the item where this row is shown.
    To do so we go up in the tree until we reach the content and force
    the reindex of it.
    """
    content = _get_content_showing_item(obj)
    if content is None:
        return

    content.reindexObject()
    logger.info("Reindex item: %s", "/".join(content.getPhysicalPath()))
