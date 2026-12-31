from app.schemas.ingestion import CONTRACTS
from app.models.forensic import MissingPerson, UnidentifiedRemains, MissingPersonDNA, UnidentifiedPersonDNA
from app.models.correlation import GroundTruthMapping
MODELS=dict(zip(CONTRACTS,(MissingPerson,UnidentifiedRemains,MissingPersonDNA,UnidentifiedPersonDNA,GroundTruthMapping)))
LOCI=set('D3S1358 VWA FGA D8S1179 D21S11 D18S51 D5S818 D13S317 D7S820 CSF1PO TPOX TH01 D16S539 D2S1338 D19S433 D12S391 D1S1656 D2S441 D10S1248 D22S1045 SE33'.split())
def fields(kind): return list(CONTRACTS[kind].model_fields)
