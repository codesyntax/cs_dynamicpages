from plone.app.contenttypes.testing import PLONE_APP_CONTENTTYPES_FIXTURE
from plone.app.multilingual.browser.setup import SetupMultilingualSite
from plone.app.robotframework.testing import REMOTE_LIBRARY_BUNDLE_FIXTURE
from plone.app.testing import applyProfile
from plone.app.testing import FunctionalTesting
from plone.app.testing import IntegrationTesting
from plone.app.testing import PloneSandboxLayer
from plone.testing.zope import WSGI_SERVER_FIXTURE
from zope.configuration import xmlconfig

import cs_dynamicpages
import plone.app.multilingual


class Layer(PloneSandboxLayer):
    defaultBases = (PLONE_APP_CONTENTTYPES_FIXTURE,)

    def setUpZope(self, app, configurationContext):
        # Load any other ZCML that is required for your tests.
        # The z3c.autoinclude feature is disabled in the Plone fixture base
        # layer.
        self.loadZCML(package=cs_dynamicpages)
        self.loadZCML(package=cs_dynamicpages, name="testing.zcml")

    def setUpPloneSite(self, portal):
        applyProfile(portal, "cs_dynamicpages:default")


FIXTURE = Layer()


class MultilingualLayer(PloneSandboxLayer):
    """Install plone.app.multilingual so LRF is a real container.

    The plain content-types fixture does not register plone.app.multilingual,
    which makes the bundled LRF FTI resolve to a plain Item. Tests that need
    to put dynamic page rows inside an LRF must use this layer.

    This layer is stacked on top of ``FIXTURE`` so both layers share the same
    site setup transaction. Two sibling layers would fight over the shared
    content-types fixture and close the ZODB connection between test classes.
    """

    defaultBases = (FIXTURE,)

    def setUpZope(self, app, configurationContext):
        # plone.app.multilingual is loaded explicitly because autoinclude is
        # disabled in the Plone fixture base layer.
        xmlconfig.file(
            "testing.zcml", plone.app.multilingual, context=configurationContext
        )
        xmlconfig.file(
            "overrides.zcml", plone.app.multilingual, context=configurationContext
        )

    def setUpPloneSite(self, portal):
        # The base FIXTURE has already applied cs_dynamicpages. Multilingual
        # replaces the LRF FTI, so re-import only the typeinfo step afterwards
        # to restore the dynamic-view method and the plone.textindexer
        # behavior. Re-applying the full profile would re-read the datagrid
        # registry record against the previous ZODB connection.
        applyProfile(portal, "plone.app.multilingual:default")
        SetupMultilingualSite().setupSite(portal, forceOneLanguage=True)
        portal.portal_setup.runImportStepFromProfile(
            "profile-cs_dynamicpages:default", "typeinfo"
        )
        workflow_tool = portal.portal_workflow
        workflow_tool.setDefaultChain("simple_publication_workflow")


MULTILINGUAL_FIXTURE = MultilingualLayer()

INTEGRATION_TESTING = IntegrationTesting(
    bases=(FIXTURE,),
    name="CsDynamicpagesLayer:IntegrationTesting",
)

MULTILINGUAL_INTEGRATION_TESTING = IntegrationTesting(
    bases=(MULTILINGUAL_FIXTURE,),
    name="CsDynamicpagesLayer:MultilingualIntegrationTesting",
)


FUNCTIONAL_TESTING = FunctionalTesting(
    bases=(FIXTURE, WSGI_SERVER_FIXTURE),
    name="CsDynamicpagesLayer:FunctionalTesting",
)


ACCEPTANCE_TESTING = FunctionalTesting(
    bases=(
        FIXTURE,
        REMOTE_LIBRARY_BUNDLE_FIXTURE,
        WSGI_SERVER_FIXTURE,
    ),
    name="CsDynamicpagesLayer:AcceptanceTesting",
)

# Aliases for backward compatibility with bobtemplates.plone naming
CS_DYNAMICPAGES_INTEGRATION_TESTING = INTEGRATION_TESTING
CS_DYNAMICPAGES_FUNCTIONAL_TESTING = FUNCTIONAL_TESTING
CS_DYNAMICPAGES_ACCEPTANCE_TESTING = ACCEPTANCE_TESTING
