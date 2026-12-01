# -*- coding: utf-8 -*-
"""RNM SPOT — nhan dien ranh gioi rung ngap man tu anh ve tinh 3 kenh."""


def classFactory(iface):
    from .plugin_main import RnmSpotPlugin
    return RnmSpotPlugin(iface)
