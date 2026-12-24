#include "SystemInfo.h"

#include <QFile>
#include <QFileInfo>
#include <QProcess>
#include <QStorageInfo>
#include <QSysInfo>
#include <QTextStream>
#include <QTimer>
#include <QStringList>

SystemInfo::SystemInfo(QObject *parent)
    : QObject(parent)
{
    refresh();
    auto *timer = new QTimer(this);
    timer->setInterval(2500);
    connect(timer, &QTimer::timeout, this, &SystemInfo::refresh);
    timer->start();
}

QString SystemInfo::hostName() const { return QSysInfo::machineHostName(); }
int SystemInfo::cpuUsage() const { return m_cpuUsage; }
int SystemInfo::memoryUsage() const { return m_memoryUsage; }
int SystemInfo::diskUsage() const { return m_diskUsage; }
QString SystemInfo::memoryLabel() const { return m_memoryLabel; }
QString SystemInfo::diskLabel() const { return m_diskLabel; }
QString SystemInfo::uptimeLabel() const { return m_uptimeLabel; }
bool SystemInfo::firewallActive() const { return m_firewallActive; }
bool SystemInfo::appArmorActive() const { return m_appArmorActive; }
bool SystemInfo::horusBusy() const { return m_horusBusy; }

void SystemInfo::probeService(const QString &unit, bool &active, QProcess *&probe)
{
    if (probe && probe->state() != QProcess::NotRunning)
        return;

    const QString systemctl = QStringLiteral("/usr/bin/systemctl");
    if (!QFileInfo::exists(systemctl)) {
        active = false;
        return;
    }

    auto *process = new QProcess(this);
    probe = process;
    connect(process, &QProcess::finished, this,
            [this, process, &active, &probe](int exitCode, QProcess::ExitStatus exitStatus) {
        if (probe != process) {
            process->deleteLater();
            return;
        }
        active = exitStatus == QProcess::NormalExit && exitCode == 0;
        probe = nullptr;
        process->deleteLater();
        emit metricsChanged();
    });
    connect(process, &QProcess::errorOccurred, this,
            [this, process, &active, &probe](QProcess::ProcessError error) {
        if (error != QProcess::FailedToStart || probe != process)
            return;
        active = false;
        probe = nullptr;
        process->deleteLater();
        emit metricsChanged();
    });
    process->start(systemctl,
                   {QStringLiteral("is-active"), QStringLiteral("--quiet"), unit});
}

void SystemInfo::updateCpuUsage()
{
    QFile statFile(QStringLiteral("/proc/stat"));
    if (!statFile.open(QIODevice::ReadOnly | QIODevice::Text))
        return;

    const QStringList fields = QString::fromLatin1(statFile.readLine())
                                   .simplified().split(QLatin1Char(' '), Qt::SkipEmptyParts);
    if (fields.size() < 5 || fields.first() != QStringLiteral("cpu"))
        return;

    quint64 total = 0;
    for (qsizetype i = 1; i < fields.size(); ++i)
        total += fields.at(i).toULongLong();

    const quint64 idle = fields.at(4).toULongLong()
                       + (fields.size() > 5 ? fields.at(5).toULongLong() : 0);

    if (m_hasCpuSample) {
        const quint64 totalDelta = total - m_previousTotal;
        const quint64 idleDelta = idle - m_previousIdle;
        if (totalDelta > 0) {
            const double busy = 100.0 * static_cast<double>(totalDelta - idleDelta)
                              / static_cast<double>(totalDelta);
            m_cpuUsage = qBound(0, qRound(busy), 100);
        }
    }

    m_previousTotal = total;
    m_previousIdle = idle;
    m_hasCpuSample = true;
}

void SystemInfo::refresh()
{
    updateCpuUsage();

    QFile memFile(QStringLiteral("/proc/meminfo"));
    if (memFile.open(QIODevice::ReadOnly | QIODevice::Text)) {
        quint64 totalKb = 0;
        quint64 availableKb = 0;
        QTextStream in(&memFile);
        while (!in.atEnd()) {
            const QString line = in.readLine();
            if (line.startsWith(QStringLiteral("MemTotal:")))
                totalKb = line.simplified().split(QLatin1Char(' ')).value(1).toULongLong();
            else if (line.startsWith(QStringLiteral("MemAvailable:")))
                availableKb = line.simplified().split(QLatin1Char(' ')).value(1).toULongLong();
        }
        if (totalKb > 0) {
            m_memoryUsage = qBound(0, qRound(100.0 * (totalKb - availableKb) / totalKb), 100);
            const double usedGb = (totalKb - availableKb) / 1024.0 / 1024.0;
            const double totalGb = totalKb / 1024.0 / 1024.0;
            m_memoryLabel = QStringLiteral("%1 / %2 GiB")
                                .arg(usedGb, 0, 'f', 1).arg(totalGb, 0, 'f', 1);
        }
    }

    const QStorageInfo root = QStorageInfo::root();
    if (root.isValid() && root.isReady() && root.bytesTotal() > 0) {
        const qint64 total = root.bytesTotal();
        const qint64 used = total - root.bytesAvailable();
        m_diskUsage = qBound(0, qRound(100.0 * static_cast<double>(used)
                                         / static_cast<double>(total)), 100);
        m_diskLabel = QStringLiteral("%1 / %2 GiB")
                          .arg(used / 1024.0 / 1024.0 / 1024.0, 0, 'f', 1)
                          .arg(total / 1024.0 / 1024.0 / 1024.0, 0, 'f', 1);
    }

    QFile uptimeFile(QStringLiteral("/proc/uptime"));
    if (uptimeFile.open(QIODevice::ReadOnly | QIODevice::Text)) {
        const QList<QByteArray> uptimeFields = uptimeFile.readLine().simplified().split(' ');
        bool uptimeOk = false;
        const double uptimeValue = uptimeFields.isEmpty()
            ? 0.0 : uptimeFields.first().toDouble(&uptimeOk);
        if (uptimeOk && uptimeValue >= 0.0) {
            const quint64 seconds = static_cast<quint64>(uptimeValue);
            const quint64 hours = seconds / 3600;
            const quint64 minutes = (seconds % 3600) / 60;
            m_uptimeLabel = QStringLiteral("%1 h %2 min").arg(hours).arg(minutes);
        }
    }

    probeService(QStringLiteral("nftables.service"), m_firewallActive, m_firewallProbe);
    probeService(QStringLiteral("apparmor.service"), m_appArmorActive, m_appArmorProbe);
    emit metricsChanged();
}


void SystemInfo::askHorus(const QString &prompt, const QString &mode)
{
    const QByteArray request = prompt.toUtf8();
    if (m_horusBusy) {
        emit horusError(QStringLiteral("HORÚS já está processando uma mensagem."));
        return;
    }
    if (request.trimmed().isEmpty() || request.size() > 20000) {
        emit horusError(QStringLiteral("A mensagem deve conter entre 1 e 20.000 bytes."));
        return;
    }

    if (mode != QStringLiteral("general") && mode != QStringLiteral("soc")) {
        emit horusError(QStringLiteral("Modo HORÚS inválido. Escolha Geral ou SOC."));
        return;
    }

    const QString executable = QStringLiteral("/usr/bin/horus");
    if (!QFileInfo::exists(executable)) {
        emit horusError(QStringLiteral("HORÚS AI não está instalado."));
        return;
    }

    auto *process = new QProcess(this);
    m_horusProcess = process;
    m_horusOutput.clear();
    m_horusErrorOutput.clear();
    m_horusOutputLimitExceeded = false;
    m_horusTimedOut = false;
    m_horusBusy = true;
    emit horusBusyChanged();

    connect(process, &QProcess::started, this, [process, request] {
        process->write(request);
        process->closeWriteChannel();
    });
    connect(process, &QProcess::readyReadStandardOutput, this, [this, process] {
        const QByteArray chunk = process->readAllStandardOutput();
        constexpr qsizetype outputLimit = 5 * 1024 * 1024;
        if (m_horusOutput.size() + chunk.size() > outputLimit) {
            m_horusOutputLimitExceeded = true;
            process->kill();
            return;
        }
        m_horusOutput.append(chunk);
    });
    connect(process, &QProcess::readyReadStandardError, this, [this, process] {
        const QByteArray chunk = process->readAllStandardError();
        constexpr qsizetype errorLimit = 64 * 1024;
        const qsizetype remaining = errorLimit - m_horusErrorOutput.size();
        if (remaining > 0)
            m_horusErrorOutput.append(chunk.left(remaining));
    });
    connect(process, &QProcess::finished, this,
            [this, process](int exitCode, QProcess::ExitStatus exitStatus) {
        if (m_horusProcess != process)
            return;
        m_horusProcess = nullptr;
        m_horusBusy = false;
        emit horusBusyChanged();

        if (m_horusTimedOut) {
            emit horusError(QStringLiteral("HORÚS excedeu o limite de execução de cinco minutos."));
        } else if (m_horusOutputLimitExceeded) {
            emit horusError(QStringLiteral("A resposta do HORÚS excedeu o limite de 5 MB."));
        } else if (exitStatus == QProcess::NormalExit && exitCode == 0) {
            const QString answer = QString::fromUtf8(m_horusOutput).trimmed();
            if (answer.isEmpty())
                emit horusError(QStringLiteral("HORÚS terminou sem retornar uma resposta."));
            else
                emit horusReply(answer);
        } else {
            QString reason = QString::fromUtf8(m_horusErrorOutput).trimmed();
            if (reason.isEmpty())
                reason = QStringLiteral("A consulta HORÚS terminou com erro (código %1).").arg(exitCode);
            emit horusError(reason.left(4000));
        }
        process->deleteLater();
    });
    connect(process, &QProcess::errorOccurred, this,
            [this, process](QProcess::ProcessError error) {
        if (error != QProcess::FailedToStart || m_horusProcess != process)
            return;
        m_horusProcess = nullptr;
        m_horusBusy = false;
        emit horusBusyChanged();
        emit horusError(QStringLiteral("Não foi possível iniciar o processo HORÚS."));
        process->deleteLater();
    });

    QTimer::singleShot(300000, process, [this, process] {
        if (m_horusProcess == process && process->state() != QProcess::NotRunning) {
            m_horusTimedOut = true;
            process->kill();
        }
    });

    process->setProgram(executable);
    process->setArguments({QStringLiteral("ask"), QStringLiteral("--mode"), mode});
    process->start();
}

bool SystemInfo::launchApplication(const QString &appId)
{
    QString program;
    QStringList arguments;

    if (appId == QStringLiteral("terminal")) {
        program = QStringLiteral("/usr/bin/foot");
    } else if (appId == QStringLiteral("files")) {
        program = QStringLiteral("/usr/bin/thunar");
    } else if (appId == QStringLiteral("monitor")) {
        program = QStringLiteral("/usr/bin/htop");
    } else if (appId == QStringLiteral("network")) {
        program = QStringLiteral("/usr/bin/nm-connection-editor");
    } else if (appId == QStringLiteral("audio")) {
        program = QStringLiteral("/usr/bin/pavucontrol");
    } else if (appId == QStringLiteral("arsenal")) {
        program = QStringLiteral("/usr/bin/foot");
        arguments = {QStringLiteral("-e"), QStringLiteral("/usr/bin/harpy-arsenal"),
                     QStringLiteral("status")};
    } else if (appId == QStringLiteral("antspy")) {
        program = QStringLiteral("/usr/bin/foot");
        arguments = {QStringLiteral("-e"), QStringLiteral("/usr/bin/antspy"),
                     QStringLiteral("status")};
    } else if (appId == QStringLiteral("packages")) {
        program = QStringLiteral("/usr/bin/foot");
        arguments = {QStringLiteral("-e"), QStringLiteral("/usr/bin/hpm"),
                     QStringLiteral("updates")};
    } else if (appId == QStringLiteral("winbridge")) {
        program = QStringLiteral("/usr/bin/foot");
        arguments = {QStringLiteral("-e"), QStringLiteral("/usr/bin/harpy-winbridge"),
                     QStringLiteral("status")};
    } else if (appId == QStringLiteral("horus-auth")) {
        program = QStringLiteral("/usr/bin/foot");
        arguments = {QStringLiteral("-e"), QStringLiteral("/usr/bin/horus"),
                     QStringLiteral("chatgpt"), QStringLiteral("connect")};
    } else if (appId == QStringLiteral("horus")) {
        program = QStringLiteral("/usr/bin/foot");
        arguments = {QStringLiteral("-e"), QStringLiteral("/usr/bin/horus"),
                     QStringLiteral("chat")};
    } else if (appId == QStringLiteral("status")) {
        program = QStringLiteral("/usr/bin/foot");
        arguments = {QStringLiteral("-e"), QStringLiteral("/usr/bin/harpyctl"),
                     QStringLiteral("status")};
    } else if (appId == QStringLiteral("security")) {
        program = QStringLiteral("/usr/bin/foot");
        arguments = {QStringLiteral("-e"), QStringLiteral("/usr/bin/harpyctl"),
                     QStringLiteral("security")};
    } else {
        emit launchFailed(QStringLiteral("Aplicativo não está na lista permitida do HDE."));
        return false;
    }

    if (!QFileInfo::exists(program)) {
        emit launchFailed(QStringLiteral("Aplicativo não instalado: ") + program);
        return false;
    }

    if (!QProcess::startDetached(program, arguments)) {
        emit launchFailed(QStringLiteral("Não foi possível iniciar o aplicativo solicitado."));
        return false;
    }
    return true;
}
