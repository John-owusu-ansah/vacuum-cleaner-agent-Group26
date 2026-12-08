# Architecture & Interface Contract

## Standardized Percept Format
`((row, col), status)` where `row` and `col` are `int` coordinates and `status` is `"DIRTY"` or `"CLEAN"`.

## Standardized Action Names
All modules must strictly use the following action strings:
- `"UP"`
- `"DOWN"`
- `"LEFT"`
- `"RIGHT"`
- `"SUCK"`
- `"NOOP"` *(Note: Never use `"NO_OP"`)*
