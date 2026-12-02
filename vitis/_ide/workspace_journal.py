# 2026-12-02T20:54:06.996311
import vitis

client = vitis.create_client()
client.set_workspace(path="vitis")

comp = client.create_hls_component(name = "CNN1D",cfg_file = ["hls_config.cfg"],template = "empty_hls_component")

