#include "HorusChat.h"
#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>

int main(int argc, char *argv[])
{
    QGuiApplication app(argc, argv);
    QGuiApplication::setApplicationName(QStringLiteral("HORÚS AI"));
    QGuiApplication::setOrganizationName(QStringLiteral("HARPY OS"));
    HorusChat chat;
    QQmlApplicationEngine engine;
    engine.rootContext()->setContextProperty(QStringLiteral("horusChat"), &chat);
    engine.loadFromModule(QStringLiteral("Harpy.HorusChat"), QStringLiteral("HorusChat"));
    if (engine.rootObjects().isEmpty())
        return 1;
    return app.exec();
}
