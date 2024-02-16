
from command.command import DZCommand
from tabulate import tabulate

import config.config as cfg

class DZInfoCommand(DZCommand):

    def run(self, **kwargs):
        keys = ["Model name", "Model API"]
        values = [cfg.GPT_MODEL, cfg.MODEL_API]
        headers = ["Key", "Value"]
        table_list = []
        for k, v in zip(keys, values):
            table_list.append([k, v])

        tab = tabulate(table_list, headers, tablefmt="html")
        print(tab)
        return tab