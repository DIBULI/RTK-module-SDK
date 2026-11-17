#include <rtk_module/sdk.hpp>
#include <chrono>
#include <iostream>
#include <thread>

int main(int argc,char** argv) {
    try {
        if(argc==1){std::cout<<rtk_module::to_json(rtk_module::Client::list_devices())<<'\n';return 0;}
        if(argc!=3){std::cerr<<"Usage: rtk-module-monitor [SERIAL SECONDS]\nRead-only; no configuration or firmware writes.\n";return 2;}
        std::size_t consumed=0;int seconds=std::stoi(argv[2],&consumed);
        if(consumed!=std::string(argv[2]).size()||seconds<1||seconds>86400)return 2;
        rtk_module::Client client(argv[1]);
        std::cout<<rtk_module::to_json(client.get_version())<<'\n';
        std::cout<<rtk_module::to_json(client.get_status())<<'\n';
        std::cout<<rtk_module::to_json(client.get_gnss_init())<<'\n';
        auto end=std::chrono::steady_clock::now()+std::chrono::seconds(seconds);
        while(std::chrono::steady_clock::now()<end) {
            const auto mode=client.get_communication_status();
            if(mode.active!=rtk_module::CommunicationMode::usb||mode.target!=mode.active) {
                std::cout<<rtk_module::to_json(client.get_status())<<'\n';
                std::this_thread::sleep_for(std::chrono::milliseconds(250));
                continue; // Read-only: never switch a connected single-wire master away.
            }
            for(const auto& event:client.read_events(250))
                if(event.type!="gnss_raw"&&event.type!="rtcm_raw"&&event.type!="nmea")
                    std::cout<<rtk_module::to_json(event)<<'\n';
        }
    } catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
