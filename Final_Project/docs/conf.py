project = "teachcourses"
author = "Kai W"
release = "0.1.0"

extensions = [
    "autoapi.extension",
    "sphinx.ext.napoleon",
    "myst_nb",
]

autoapi_dirs = ["../src"]
autoapi_ignore = ["*/.ipynb_checkpoints/*"]
autoapi_options = [
    "members",
    "undoc-members",
    "show-module-summary",
    "imported-members",
]
autoapi_add_toctree_entry = False

napoleon_numpy_docstring = True
nb_execution_mode = "off"

html_theme = "sphinx_rtd_theme"
exclude_patterns = ["_build", "**/.ipynb_checkpoints"]