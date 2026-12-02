# Vérification sur PC (Linux, WSL ou MinGW) sans outils Xilinx
test:
	mkdir -p build
	g++ -std=c++14 -O2 -Wall -Wno-unknown-pragmas -Wno-unused-label -Ihls hls/cnn_ecg.cpp hls/tb_cnn_ecg.cpp -o build/tb
	./build/tb
