# À lancer depuis la racine du projet :
#   vitis-run --mode hls --tcl hls/run_hls.tcl
set root [file normalize [file dirname [info script]]/..]
file mkdir $root/build
cd $root/build

open_project -reset hls_ecg
set_top ecg_cnn
add_files $root/hls/cnn_ecg.cpp -cflags "-I$root/hls"
add_files -tb $root/hls/tb_cnn_ecg.cpp -cflags "-I$root/hls"

open_solution -reset sol1 -flow_target vivado
set_part xc7z010clg400-1
create_clock -period 10
config_interface -m_axi_addr64=0

csim_design
csynth_design
# cosim_design          ;# facultatif, long et gourmand en mémoire
export_design -format ip_catalog
exit
