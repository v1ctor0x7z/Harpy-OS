#include "SystemInfo.h"

#include <QDebug>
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

    const bool smokeTest = qEnvironmentVariableIsSet("HARPY_HDE_SMOKE_TEST");
    SystemInfo systemInfo;
    QQmlApplicationEngine engine;
    engine.rootContext()->setContextProperty(QStringLiteral("systemInfo"), &systemInfo);
    engine.rootContext()->setContextProperty(QStringLiteral("harpySmokeTest"), smokeTest);
    engine.loadFromModule(QStringLiteral("Harpy.Desktop"), QStringLiteral("Main"));
    if (engine.rootObjects().isEmpty())
        return 1;

    // Fail the CI smoke run if the QML-side SVG assertions never complete.
    if (smokeTest) {
        QTimer::singleShot(7000, &app, [&app] {
            qCritical().noquote() << "HARPY_HDE_SMOKE_TIMEOUT: SVG assertions did not complete";
            app.exit(2);
        });
    }

    return app.exec();
}
