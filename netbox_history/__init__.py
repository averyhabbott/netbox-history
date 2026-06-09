from netbox.plugins import PluginConfig

from .registry import SEARCHABLE_FIELDS  # noqa: F401  (re-exported for convenience)

__version__ = '0.1.1'


class NetBoxHistoryConfig(PluginConfig):
    name = 'netbox_history'
    verbose_name = 'History'
    description = 'Search changelog snapshots by field value, including deleted objects'
    version = __version__
    author = 'Avery Abbott'
    author_email = 'averyhabbott@yahoo.com'
    base_url = 'history'
    min_version = '4.5.0'
    max_version = '4.6.99'


config = NetBoxHistoryConfig
