from typing import Literal
from .forensic import Contract, MissingPersonInput, UnidentifiedRemainsInput
from .dna import MissingDNAInput, UnidentifiedDNAInput
from .correlation import GroundTruthInput
DatasetType=Literal['missing_persons','unidentified_remains','missing_person_dna','unidentified_person_dna','ground_truth_mapping']
CONTRACTS={'missing_persons':MissingPersonInput,'unidentified_remains':UnidentifiedRemainsInput,'missing_person_dna':MissingDNAInput,'unidentified_person_dna':UnidentifiedDNAInput,'ground_truth_mapping':GroundTruthInput}
class ImportOptions(Contract):
    dataset_type: DatasetType
    mode: Literal['append','replace']
    mapping: dict[str,str]
