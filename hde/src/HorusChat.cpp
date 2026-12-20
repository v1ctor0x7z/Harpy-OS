#include "HorusChat.h"
#include <QFileInfo>

HorusChat::HorusChat(QObject *parent) : QObject(parent)
{
    connect(&m_process, &QProcess::started, this, [this]() {\n        m_process.write(m_pendingMessage);\n        m_process.closeWriteChannel();\n    });\n    connect(&m_process, &QProcess::finished, this,
            [this](int exitCode, QProcess::ExitStatus exitStatus) {
        const QString output = QString::fromUtf8(m_process.readAllStandardOutput()).trimmed();
        const QString error = QString::fromUtf8(m_process.readAllStandardError()).trimmed();
        m_busy = false;
        emit busyChanged();
        m_status = exitCode == 0 && exitStatus == QProcess::NormalExit
            ? QStringLiteral("Resposta recebida")
            : QStringLiteral("Falha na solicitação");
        emit statusChanged();
        if (exitCode == 0 && exitStatus == QProcess::NormalExit && !output.isEmpty())
            emit responseReady(output);
        else
            emit requestFailed(error.isEmpty() ? QStringLiteral("HORÚS não retornou uma resposta.") : error);
    });
    connect(&m_process, &QProcess::errorOccurred, this, [this](QProcess::ProcessError) {
        if (m_process.state() == QProcess::NotRunning && m_busy) {
            m_busy = false;
            emit busyChanged();
            m_status = QStringLiteral("HORÚS indisponível");
            emit statusChanged();
            emit requestFailed(QStringLiteral("Não foi possível iniciar /usr/bin/horus. Verifique a instalação e a configuração do modelo."));
        }
    });
}
bool HorusChat::busy() const { return m_busy; }
QString HorusChat::status() const { return m_status; }
void HorusChat::sendMessage(const QString &message)
{
    const QString clean = message.trimmed();
    if (m_busy || clean.isEmpty())
        return;
    if (clean.size() > 20000) {
        emit requestFailed(QStringLiteral("A mensagem excede o limite de 20.000 caracteres."));
        return;
    }
    const QString program = QStringLiteral("/usr/bin/horus");
    if (!QFileInfo::exists(program)) {
        emit requestFailed(QStringLiteral("O executável /usr/bin/horus não foi encontrado."));
        return;
    }
    m_busy = true;
    emit busyChanged();
    m_status = QStringLiteral("HORÚS está pensando…");
    emit statusChanged();
    m_pendingMessage = clean.toUtf8();\n    m_process.start(program, {QStringLiteral("ask"), QStringLiteral("--stdin")});
}
