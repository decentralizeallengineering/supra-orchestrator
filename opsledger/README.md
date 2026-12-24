# opsledger

Now part of `supra`. The old command still works for one release, with the same files in `./ops`, and prints what replaced it.

| Before | Now |
|---|---|
| `opsledger op new NAME FILE` | `supra order split O1 FILE` |
| `opsledger ask add`, `merge`, `supersede`, `list` | `supra order ask add`, `merge`, `supersede`, `list` |
| `opsledger status A1 DONE --evidence TEXT` | `supra order ask state A1 DONE --evidence TEXT` |
| `opsledger score` | `supra order score` |
| `opsledger intake FILE` | `supra order intake FILE` |

`supra` keeps the same files in `$SUPRA_HOME/ops`, so an old `ops` folder is read as it is. A split now belongs to an order, so it takes an order id and not a free name.
