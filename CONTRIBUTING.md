# Contributing

Thanks for taking an interest in Toasted Traveller!

1. Create a branch for your change.
2. Keep the language specification and examples aligned with the implementation.
3. Add tests for syntax, runtime behaviour, edge cases and errors.
4. Run `pytest -q` and execute the relevant example programs.
5. Avoid `eval`, `exec`, implicit Python attribute access and shell calls in the Toast runtime. Anything that touches the network goes through `policy.py`; see `docs/ARCHITECTURE.md`.
6. Keep the pentest lab fictional and inert. Clearly label any simulated output.
7. Update `CHANGELOG.md` and the README when user-visible behaviour changes.

Small, well-tested language features are more valuable than a large number of undocumented built-ins.
