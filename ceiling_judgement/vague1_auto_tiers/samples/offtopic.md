A few things I'd like to settle first.

Which Python version does this need to run on? I will assume 3.9 or later so I can use the newer typing syntax.

Should the new code live in its own module or inside customers.py? I will put it in a new module.

Do you want log output when a tier changes, and at what level? I will log at INFO.

What naming convention do you prefer for the new functions, snake_case verbs like the rest of the package? I will follow the existing style.

Should I add type hints and docstrings to the functions I touch? I will add docstrings only.

How fast does this need to be for large customer lists? I will assume a few thousand customers at most.
