from . import logger
from plone import api
from plone.dexterity.interfaces import IDexterityContainer


def upgrade(setup_tool=None):
    """Reindex dynamic pages so that featured row texts are indexed."""
    logger.info("Running upgrade (Python): Reindex dynamic pages")

    portal = api.portal.get()
    brains = api.content.find(
        context=portal,
        object_provides=IDexterityContainer,
    )

    reindexed = 0
    for brain in brains:
        content = brain.getObject()
        if content.getLayout() != "dynamic-view":
            continue
        content.reindexObject(idxs=["SearchableText"])
        reindexed += 1

    logger.info("Reindexed %s dynamic pages", reindexed)
