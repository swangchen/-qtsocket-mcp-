#ifndef AICHANDIALOG_H
#define AICHANDIALOG_H

#include <QDialog>
#include <QFile>
#include <QTextStream>

QT_BEGIN_NAMESPACE
namespace Ui {
class AichanDialog;
}
QT_END_NAMESPACE

class AichanDialog : public QDialog
{
    Q_OBJECT

public:
    AichanDialog(QWidget *parent = nullptr);
    ~AichanDialog();

    uint32_t getSelectedChannels() const;
    void updateStatusDisplay();
    void logToFile(const QString &message);

private slots:
    void onChannelStateChanged();

private:
    Ui::AichanDialog *ui;
    QFile *logFile;
    QTextStream *logStream;
};
#endif // AICHANDIALOG_H