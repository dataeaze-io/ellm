import importlib

def command_handler(mode):
    mode = str(mode)
    full_import_path = f"backend.command.command.{mode.lower()}"
    command_class = getattr(importlib.import_module(full_import_path), mode)
    command = command_class()
    return command
