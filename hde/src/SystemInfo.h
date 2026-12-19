#pragma once

#include <QObject>
#include <QString>

class SystemInfo final : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QString hostName READ hostName CONSTANT)
    Q_PROPERTY(int cpuUsage READ cpuUsage NOTIFY metricsChanged)
    Q_PROPERTY(int memoryUsage READ memoryUsage NOTIFY metricsChanged)
    Q_PROPERTY(int diskUsage READ diskUsage NOTIFY metricsChanged)
    Q_PROPERTY(QString memoryLabel READ memoryLabel NOTIFY metricsChanged)
    Q_PROPERTY(QString diskLabel READ diskLabel NOTIFY metricsChanged)
    Q_PROPERTY(QString uptimeLabel READ uptimeLabel NOTIFY metricsChanged)
    Q_PROPERTY(bool firewallActive READ firewallActive NOTIFY metricsChanged)
    Q_PROPERTY(bool appArmorActive READ appArmorActive NOTIFY metricsChanged)

public:
    explicit SystemInfo(QObject *parent = nullptr);

    QString hostName() const;
    int cpuUsage() const;
    int memoryUsage() const;
    int diskUsage() const;
    QString memoryLabel() const;
    QString diskLabel() const;
    QString uptimeLabel() const;
    bool firewallActive() const;
    bool appArmorActive() const;

    Q_INVOKABLE bool launchApplication(const QString &appId);

signals:
    void metricsChanged();
    void launchFailed(const QString &reason);

private slots:
    void refresh();

private:
    bool serviceActive(const QString &unit) const;
    void updateCpuUsage();

    int m_cpuUsage = 0;
    int m_memoryUsage = 0;
    int m_diskUsage = 0;
    QString m_memoryLabel = QStringLiteral("—");
    QString m_diskLabel = QStringLiteral("—");
    QString m_uptimeLabel = QStringLiteral("—");
    bool m_firewallActive = false;
    bool m_appArmorActive = false;
    quint64 m_previousTotal = 0;
    quint64 m_previousIdle = 0;
    bool m_hasCpuSample = false;
};
