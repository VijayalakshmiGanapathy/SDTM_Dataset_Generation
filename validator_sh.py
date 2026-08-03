from pyshacl import validate

# Paths to your files
data_file = "d:/git/edits/rules/Run1.ttl"
shapes_file = "d:/git/edits/rules/SD0003.ttl"

# Validate the data file against the SHACL shapes file
results = validate(
    data_graph=data_file,
    shacl_graph=shapes_file,
    inference='rdfs',
    serialize_report_graph=True
)

conforms, report_graph, report_text = results

print("Conforms:", conforms)
print("Report:\n", report_text)
with open("shacl_report.ttl", "wb") as f:
    f.write(report_graph)
if hasattr(report_graph, 'serialize'):
    with open("shacl_report.ttl", "wb") as f:
        f.write(report_graph.serialize(format="turtle"))

# from pyshacl import validate
# from rdflib import Graph

# # Paths to your files
# data_file = "D:/Bug Fix Rules/Data-Rerun/YZ.ttl"
# shapes_file = "D:/Bug Fix Rules/ALL2/SD1079.ttl"
# order_file = "D:/Bug Fix Rules/ALL2/sdtm_variable_order.ttl"

# # Load data graph
# data_graph = Graph()
# data_graph.parse(data_file, format="turtle")

# # Load SDTM variable order ontology into same graph
# data_graph.parse(order_file, format="turtle")

# # Validate
# results = validate(
#     data_graph=data_graph,
#     shacl_graph=shapes_file,
#     inference='rdfs',
#     serialize_report_graph=True
# )

# conforms, report_graph, report_text = results

# print("Conforms:", conforms)
# print("Report:\n", report_text)

# with open("shacl_report.ttl", "wb") as f:
#     f.write(report_graph)

# if hasattr(report_graph, 'serialize'):
#     with open("shacl_report.ttl", "wb") as f:
#         f.write(report_graph.serialize(format="turtle"))