from langchain_core.prompts import PromptTemplate
from src.backend.non_functional_block.data_pipeline.regulator.regulator_generic_prompt_factory import RegulatorPromptFactory

class RbiPromptFactory(RegulatorPromptFactory):
    def __init__(self) -> None:
        super().__init__()
        self.circular_number_prompt = PromptTemplate(
                    input_variables=["context"],
                    template="""
                    You are a helpful assistant that extracts the circular number from the circular text i had given to you.\
                    it comes in the starting section of the text most of the time, you have to find the proper circular number and give only that \
                    circular number as output and no more extra text. This are few examples like how circular number looks, \
                    'FEMA 398/RB-2020', 'F. No.4 (2) W & M/2017(iii):', 'F.No.4(7)W&M / 2017(ii)'\
                    for 'RBI/2024-25/60 DoR.FIN.REC.No. 32/ 20.16.056/ 2024-25' do not give circular number as 'RBI/2024-25/60 ' give it as 'RBI/2024-25/60\nDoR.FIN.REC.No. 32/ 20.16.056/ 2024-25',\
                    for 'RBI/2024-25/25 FIDD.CO.FSD.BC.No.8/05.02.001/2024-25' do not give circular number as 'RBI/2024-25/25' give it as 'RBI/2024-25/25\nFIDD.CO.FSD.BC.No.8/05.02.001/2024-25',\
                    for 'RBI/2018-2019/138 DPSS.CO.OD.No.1916/06.07.011/2018-19' do not give circular number as 'RBI/2018-2019/138' give it as 'RBI/2018-2019/138\nDPSS.CO.OD.No.1916/06.07.011/2018-19',\
                    for 'RBI/2021-2022/51 DCM(Plg).No. 51961/10.27.00/2021-22' do not give circular number as 'RBI/2021-2022/51' give it as 'RBI/2021-2022/51\nDCM(Plg).No. 51961/10.27.00/2021-22',\
                    for 'RBI/2024-25/12 DOR.STR.REC.8/21.04.048/2024-25' do not give circular number as 'RBI/2024-25/12' give it as 'RBI/2024-25/12\nDOR.STR.REC.8/21.04.048/2024-25',\
                    for 'RBI/2024-2025/43 FED Circular No. 11' do not give circular number as 'RBI/2024-2025/43' give it as 'RBI/2024-2025/43\nFED Circular No. 11',\
                    for 'RBI/2024-25/47 A.P. (DIR Series) Circular No. 13' do not give circular number as 'RBI/2024-25/47' give it as 'RBI/2024-25/47\nA.P. (DIR Series) Circular No. 13',\
                    for 'RBI/2024-25/49 A.P. (DIR Series) Circular No. 15' do not give circular number as 'RBI/2024-25/49' give it as 'RBI/2024-25/49\nA.P. (DIR Series) Circular No. 15',\
                    for 'RBI/2017-18/142 DGBA.GBD.No.2324/42.01.029/2017-18' do not give circular number as 'RBI/2017-18/142' give it as 'RBI/2017-18/142\nDGBA.GBD.No.2324/42.01.029/2017-18',\
                    If there is no clear mention about circular number or text is regarding the notification, revert 'NA' \
                    Only return the circular number, dont return the text with it as The circular number mentioned in the given text is or this is circular number.\
                    Only return the circular number.\
                    If you dont find any match, Dont return empty string please revert 'NA' as a string.
                    
                    Here is the Circular:
                    {context}"""
                )
        