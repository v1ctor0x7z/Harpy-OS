cmake_minimum_required(VERSION 3.21)
project(harpy-hde VERSION 0.1.0 LANGUAGES CXX)

include(CTest)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(Qt6 6.5 REQUIRED COMPONENTS Core Gui Qml Quick QuickControls2)
qt_standard_project_setup(REQUIRES 6.5)

qt_add_executable(harpy-hde
    src/main.cpp
    src/SystemInfo.cpp
    src/SystemInfo.h
)

qt_add_qml_module(harpy-hde
    URI Harpy.Desktop
    VERSION 1.0
    QML_FILES qml/Main.qml
)

target_link_libraries(harpy-hde PRIVATE Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick Qt6::QuickControls2)

if(BUILD_TESTING)
    add_test(NAME hde-qml-smoke COMMAND harpy-hde)
    set_tests_properties(hde-qml-smoke PROPERTIES
        ENVIRONMENT "HARPY_HDE_SMOKE_TEST=1;QT_QPA_PLATFORM=offscreen;QT_QUICK_BACKEND=software"
        TIMEOUT 10
    )
endif()

install(TARGETS harpy-hde RUNTIME DESTINATION bin)
install(FILES assets/harpy-wallpaper.svg assets/harpy-mark.svg DESTINATION share/harpy/hde)
# Optional original composite reference artwork supplied by the HARPY OS project owner.
if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/assets/harpy-desktop-reference.webp")
    install(FILES assets/harpy-desktop-reference.webp DESTINATION share/harpy/hde)
endif()
install(FILES data/harpy-hde.desktop DESTINATION share/wayland-sessions)
install(FILES data/labwc/rc.xml DESTINATION /etc/xdg/labwc)
install(PROGRAMS data/labwc/autostart DESTINATION /etc/xdg/labwc)
install(PROGRAMS data/harpy-hde-session DESTINATION bin)

# Standalone conversational HORÚS client for the desktop shell.
qt_add_executable(harpy-horus-chat
    src/chat_main.cpp
    src/HorusChat.cpp
    src/HorusChat.h
)
qt_add_qml_module(harpy-horus-chat
    URI Harpy.HorusChat
    VERSION 1.0
    QML_FILES qml/HorusChat.qml
)
target_link_libraries(harpy-horus-chat PRIVATE Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick Qt6::QuickControls2)
install(TARGETS harpy-horus-chat RUNTIME DESTINATION bin)
