1. Should the expiry job write to a log file, and where should that file live? Assumption: no log file, standard output only.
2. Is there a preferred name for the new module, for example `expiry.py` or `credit_expiry.py`? Assumption: `expiry.py`.
3. Which Python versions must be supported? Assumption: whatever the package runs on now.
4. Do you want the new functions covered by unit tests in the same style as the others? Assumption: yes.
5. Should the JSON file stay indented with two spaces? Assumption: yes, unchanged.
6. Is there a code formatter or line length I should stick to? Assumption: keep to the surrounding style.
