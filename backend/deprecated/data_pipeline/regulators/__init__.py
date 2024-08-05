# import importlib
# import sys
# from typing import Any

# #print(sys.path)

# _module_lookup = {
#     "RbiDocumentPull": ".rbi.document_pull",
# }
# _core_module_lookup = {
#     "DocumentPull": "core",
# }


# def __getattr__(name: str) -> Any:
#     if name in _module_lookup:
#         module = importlib.import_module(_module_lookup[name], package="regulators")
#         return getattr(module, name)

#     if name in _core_module_lookup:
#         module = importlib.import_module(_core_module_lookup[name],) 
#         return getattr(module, name)
#     raise AttributeError(f"module {__name__} has no attribute {name}")


# __all__ = list(_module_lookup.keys())
