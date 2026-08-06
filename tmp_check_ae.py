from pathlib import Path
from analyzers.rule_analyzer import RuleAnalyzer
from dataset_generation.dataset_generator import DatasetGenerator

rule = 'SD0002'
domain = 'AE'
model = RuleAnalyzer().analyze(rule, domain)
print('variables', len(model.variables))
print('first', [v.name for v in model.variables[:5]])
out = Path('data/output/tmp_test')
path = DatasetGenerator().generate(model, {'generation': {'record_count': 2}}, out)
print('generated', path)
