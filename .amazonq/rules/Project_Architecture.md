Keep the project modular.

Separate:

- config
- services
- utilities
- validators
- generators
- models
- tests

Avoid putting business logic inside main.py.

If this module introduces any new design decisions or dependencies, update the architecture documentation accordingly