
from command.command import DZCommand
from tabulate import tabulate

# import config.config as cfg

class Info(DZCommand):

    def run(self, **kwargs):
        cfg = kwargs['cfg']
        keys = ["Model name", "Model API"]
        values = [cfg['GENERATOR']['MODEL_NAME'], cfg['GENERATOR']['MODEL_API']]
        headers = ["Key", "Value"]
        table_list = []
        for k, v in zip(keys, values):
            table_list.append([k, v])

        tab = tabulate(table_list, headers, tablefmt="html")
        print(tab)
        return tab