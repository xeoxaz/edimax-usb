savedcmd_edimax_h2c.mod := printf '%s\n'   edimax_h2c.o | awk '!x[$$0]++ { print("./"$$0) }' > edimax_h2c.mod
