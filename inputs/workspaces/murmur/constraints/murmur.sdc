# To include after the clocks of the board are defined. The names are those of the ports of mmr_top.
# The two clocks are not related.
set_clock_groups -asynchronous -group [get_clocks pclk] -group [get_clocks sclk]

# The line has no clock of its own.
set_false_path -from [get_ports rxd]
set_false_path -to   [get_ports txd]
