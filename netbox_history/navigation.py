from netbox.plugins.navigation import PluginMenu, PluginMenuItem

items = (
    PluginMenuItem(
        link='plugins:netbox_history:search',
        link_text='History Search',
        auth_required=True,
        permissions=['core.view_objectchange'],
    ),
)

menu = PluginMenu(
    label='History',
    groups=(('Changelog', items),),
    icon_class='mdi mdi-history',
)
