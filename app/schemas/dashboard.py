from .forensic import Contract
class DashboardCounts(Contract):
    missing_persons: int
    unidentified_remains: int
    missing_person_dna: int
    unidentified_person_dna: int
    candidate_pairs: int
    investigations: int
