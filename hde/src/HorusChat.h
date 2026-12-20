#pragma once
#include <QByteArray>\n#include <QObject>
#include <QProcess>
#include <QString>

class HorusChat final : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool busy READ busy NOTIFY busyChanged)
    Q_PROPERTY(QString status READ status NOTIFY statusChanged)
public:
    explicit HorusChat(QObject *parent = nullptr);
    bool busy() const;
    QString status() const;
    Q_INVOKABLE void sendMessage(const QString &message);
signals:
    void busyChanged();
    void statusChanged();
    void responseReady(const QString &text);
    void requestFailed(const QString &message);
private:
    QProcess m_process;\n    QByteArray m_pendingMessage;
    bool m_busy = false;
    QString m_status = QStringLiteral("Pronto");
};
