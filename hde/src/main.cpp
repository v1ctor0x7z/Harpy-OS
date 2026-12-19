#include "SystemInfo.h"

#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickWindow>
#include <QTimer>
#include <QtQml>

int main(int argc, char *argv[])
{
    QGuiApplication app(argc, argv);
    QGuiApplication::setApplicationName(QStringLiteral("HARPY HDE"));
    QGuiApplication::setOrganizationName(QStringLiteral("HARPY OS"));
    QGuiApplication::setDesktopFileName(QStringLiteral("harpy-hde"));

    SystemInfo systemInfo;
    QQmlApplicationEngine engine;
    engine.rootContext()->setContextProperty(QStringLiteral("systemInfo"), &systemInfo);
    engine.loadFromModule(QStringLiteral("Harpy.Desktop"), QStringLiteral("Main"));
    if (engine.rootObjects().isEmpty())
        return 1;

    // CI-only smoke-test mode: load the real QML scene, then exit cleanly.
    if (qEnvironmentVariableIsSet("HARPY_HDE_SMOKE_TEST"))
        QTimer::singleShot(1500, &app, &QCoreApplication::quit);

    return app.exec();
}
