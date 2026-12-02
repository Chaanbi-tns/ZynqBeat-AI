# Crée le block design, génère le bitstream et copie ecg.bit / ecg.hwh dans pynq/.
#   vivado -mode batch -source vivado/build_bd.tcl
set root [file normalize [file dirname [info script]]/..]
set ipdir $root/build/hls_ecg/sol1/impl/ip
if {![file exists $ipdir]} { error "IP introuvable : lancez d'abord hls/run_hls.tcl ($ipdir)" }

set_param board.repoPaths [list $root/vivado/board_files]
set board [lindex [get_board_parts -quiet -latest_file_version {*zybo-z7-10:*}] 0]
if {$board eq ""} { error "Fichiers de carte Zybo Z7-10 introuvables dans vivado/board_files" }

create_project ecg $root/build/vivado -part xc7z010clg400-1 -force
set_property board_part $board [current_project]
set_property ip_repo_paths $ipdir [current_project]
update_ip_catalog

create_bd_design ecg
set ps [create_bd_cell -type ip -vlnv xilinx.com:ip:processing_system7 ps7]
apply_bd_automation -rule xilinx.com:bd_rule:processing_system7 \
    -config {make_external "FIXED_IO, DDR" apply_board_preset "1"} $ps
set_property -dict [list CONFIG.PCW_USE_S_AXI_HP0 {1} \
    CONFIG.PCW_FPGA0_PERIPHERAL_FREQMHZ {100}] $ps

set vlnv [get_ipdefs -filter {NAME == ecg_cnn}]
set ip  [create_bd_cell -type ip -vlnv $vlnv ecg_cnn_0]
set rst [create_bd_cell -type ip -vlnv xilinx.com:ip:proc_sys_reset rst0]
set scc [create_bd_cell -type ip -vlnv xilinx.com:ip:smartconnect smc_ctrl]
set scm [create_bd_cell -type ip -vlnv xilinx.com:ip:smartconnect smc_mem]
set_property -dict [list CONFIG.NUM_SI {1} CONFIG.NUM_MI {1}] $scc
set_property -dict [list CONFIG.NUM_SI {2} CONFIG.NUM_MI {1}] $scm

# Contrôle : ARM -> registres de l'IP
connect_bd_intf_net [get_bd_intf_pins ps7/M_AXI_GP0]  [get_bd_intf_pins smc_ctrl/S00_AXI]
connect_bd_intf_net [get_bd_intf_pins smc_ctrl/M00_AXI] [get_bd_intf_pins ecg_cnn_0/s_axi_control]
# Données : IP -> DDR
connect_bd_intf_net [get_bd_intf_pins ecg_cnn_0/m_axi_gmem0] [get_bd_intf_pins smc_mem/S00_AXI]
connect_bd_intf_net [get_bd_intf_pins ecg_cnn_0/m_axi_gmem1] [get_bd_intf_pins smc_mem/S01_AXI]
connect_bd_intf_net [get_bd_intf_pins smc_mem/M00_AXI] [get_bd_intf_pins ps7/S_AXI_HP0]

# Horloge 100 MHz et reset
connect_bd_net [get_bd_pins ps7/FCLK_CLK0] \
    [get_bd_pins ps7/M_AXI_GP0_ACLK] [get_bd_pins ps7/S_AXI_HP0_ACLK] \
    [get_bd_pins smc_ctrl/aclk] [get_bd_pins smc_mem/aclk] \
    [get_bd_pins ecg_cnn_0/ap_clk] [get_bd_pins rst0/slowest_sync_clk]
connect_bd_net [get_bd_pins ps7/FCLK_RESET0_N] [get_bd_pins rst0/ext_reset_in]
connect_bd_net [get_bd_pins rst0/peripheral_aresetn] \
    [get_bd_pins smc_ctrl/aresetn] [get_bd_pins smc_mem/aresetn] [get_bd_pins ecg_cnn_0/ap_rst_n]

assign_bd_address
validate_bd_design
save_bd_design

set bd [get_files ecg.bd]
add_files -norecurse [make_wrapper -files $bd -top]
set_property top ecg_wrapper [current_fileset]
update_compile_order -fileset sources_1

launch_runs impl_1 -to_step write_bitstream -jobs 2
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} { error "Implémentation échouée : voir les journaux" }

file copy -force $root/build/vivado/ecg.runs/impl_1/ecg_wrapper.bit $root/pynq/ecg.bit
file copy -force $root/build/vivado/ecg.gen/sources_1/bd/ecg/hw_handoff/ecg.hwh $root/pynq/ecg.hwh
open_run impl_1
report_utilization    -file $root/build/utilisation.rpt
report_timing_summary -file $root/build/timing.rpt
report_power          -file $root/build/puissance.rpt
puts "WNS = [get_property STATS.WNS [get_runs impl_1]] ns (doit être >= 0)"
puts "OK : pynq/ecg.bit et pynq/ecg.hwh"
