"""
Unit tests for parser module (IntentParser, CommandRouter).
"""
from voice_intent.parser import IntentParser
from voice_intent.router import CommandRouter
from core.controller import AppController

def test_intentparser_init():
    parser = IntentParser()
    assert hasattr(parser, 'parse')

def test_commandrouter_init():
    controller = AppController()
    router = CommandRouter(controller)
    assert hasattr(router, 'route')
