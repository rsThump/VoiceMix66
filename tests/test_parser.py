"""
Unit tests for parser module (IntentParser, CommandRouter).
"""
from parser.intent_parser import IntentParser
from parser.command_router import CommandRouter
from core.app_controller import AppController

def test_intentparser_init():
    parser = IntentParser()
    assert hasattr(parser, 'parse')

def test_commandrouter_init():
    controller = AppController()
    router = CommandRouter(controller)
    assert hasattr(router, 'route')
