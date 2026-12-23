from cs_dynamicpages.views.dynamic_view import DynamicView
from plone import api
from plone.app.layout.globals.layout import IBodyClassAdapter
from zope.component import adapter
from zope.interface import implementer
from zope.interface import Interface


@adapter(Interface, Interface)
@implementer(IBodyClassAdapter)
class DynamicViewFolderClasses:
    def __init__(self, context, request):
        self.context = context
        self.request = request

    def get_classes(self, template, view):
        """Add body classes for dynamic-view editing and clean iframe previews.

        Clean preview applies to any page loaded with ``?cs_preview=1`` so
        following links inside the preview iframe also stays free of edit
        chrome. Other pages keep their normal body classes.
        """
        if self.request.get("cs_preview") == "1":
            return ["iframe-preview"]
        if isinstance(view, DynamicView):
            can_edit = api.user.has_permission(
                "Modify portal content", obj=self.context
            )
            if can_edit:
                return ["can_edit"]
            return []
        return []
