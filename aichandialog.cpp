#include "aichandialog.h"
#include "ui_aichandialog.h"
#include <QCheckBox>
#include <QDateTime>
#include <QDir>

AichanDialog::AichanDialog(QWidget *parent)
    : QDialog(parent)
    , ui(new Ui::AichanDialog)
    , logFile(nullptr)
    , logStream(nullptr)
{
    ui->setupUi(this);
    
    // 初始化日志文件
    QString logPath = QDir::currentPath() + "/channel_log.txt";
    logFile = new QFile(logPath);
    if (logFile->open(QIODevice::WriteOnly | QIODevice::Append | QIODevice::Text)) {
        logStream = new QTextStream(logFile);
#if QT_VERSION < QT_VERSION_CHECK(6, 0, 0)
        logStream->setCodec("UTF-8");
#endif

        // 写入启动标记
        QString startMsg = QString("\n========== 程序启动 [%1] ==========\n")
                           .arg(QDateTime::currentDateTime().toString("yyyy-MM-dd hh:mm:ss"));
        *logStream << startMsg;
        logStream->flush();
        
        // 在界面上显示日志路径
        ui->textEditOutput->append(QString("日志文件: %1").arg(logPath));
    } else {
        ui->textEditOutput->append(QString("警告: 无法创建日志文件: %1").arg(logPath));
    }
    
    // 连接所有复选框的状态变化信号
    for (int i = 1; i <= 8; ++i) {
        QString checkBoxName = (i == 1) ? "checkBox" : QString("checkBox_%1").arg(i);
        QCheckBox *checkBox = ui->groupBox->findChild<QCheckBox*>(checkBoxName);
        if (!checkBox) {
            checkBox = ui->groupBox_2->findChild<QCheckBox*>(checkBoxName);
        }
        if (checkBox) {
            connect(checkBox, &QCheckBox::stateChanged, this, &AichanDialog::onChannelStateChanged);
        }
    }
    
    // 初始化显示
    updateStatusDisplay();
}

AichanDialog::~AichanDialog()
{
    // 写入关闭标记
    if (logStream) {
        QString endMsg = QString("========== 程序关闭 [%1] ==========\n")
                         .arg(QDateTime::currentDateTime().toString("yyyy-MM-dd hh:mm:ss"));
        *logStream << endMsg;
        logStream->flush();
    }
    
    // 清理资源
    if (logStream) {
        delete logStream;
        logStream = nullptr;
    }
    if (logFile) {
        logFile->close();
        delete logFile;
        logFile = nullptr;
    }
    
    delete ui;
}

uint32_t AichanDialog::getSelectedChannels() const
{
    uint32_t result = 0;
    
    // 使用循环检查所有8个复选框
    for (int i = 1; i <= 8; ++i) {
        // 构造复选框的名称：checkBox, checkBox_2, checkBox_3, ..., checkBox_8
        QString checkBoxName = (i == 1) ? "checkBox" : QString("checkBox_%1").arg(i);
        
        // 查找对应的复选框组件
        QCheckBox *checkBox = ui->groupBox->findChild<QCheckBox*>(checkBoxName);
        
        // 如果在第一个groupBox中没有找到，尝试在第二个groupBox中查找
        if (!checkBox) {
            checkBox = ui->groupBox_2->findChild<QCheckBox*>(checkBoxName);
        }
        
        // 如果找到并且被选中，设置对应的位
        if (checkBox && checkBox->isChecked()) {
            // ch1对应第7位 (0b10000000), ch2对应第6位 (0b01000000), ..., ch8对应第0位 (0b00000001)
            int bitPosition = 8 - i;
            result |= (1 << bitPosition);
        }
    }
    
    return result;
}

void AichanDialog::updateStatusDisplay()
{
    QStringList selectedChannels;
    
    for (int i = 1; i <= 8; ++i) {
        QString checkBoxName = (i == 1) ? "checkBox" : QString("checkBox_%1").arg(i);
        QCheckBox *checkBox = ui->groupBox->findChild<QCheckBox*>(checkBoxName);
        if (!checkBox) {
            checkBox = ui->groupBox_2->findChild<QCheckBox*>(checkBoxName);
        }
        
        if (checkBox && checkBox->isChecked()) {
            selectedChannels.append(QString("CH%1").arg(i));
        }
    }
    
    // 更新状态标签
    if (selectedChannels.isEmpty()) {
        ui->labelStatus->setText("未选择任何通道");
        ui->labelStatus->setStyleSheet("color: gray; font-size: 14px; font-weight: bold;");
    } else {
        ui->labelStatus->setText(QString("当前选择: %1").arg(selectedChannels.join(", ")));
        ui->labelStatus->setStyleSheet("color: green; font-size: 14px; font-weight: bold;");
    }
}

void AichanDialog::logToFile(const QString &message)
{
    if (logStream) {
        *logStream << message << "\n";
        logStream->flush();
    }
}

void AichanDialog::onChannelStateChanged()
{
    // 获取变化的复选框
    QCheckBox *changedBox = qobject_cast<QCheckBox*>(sender());
    if (!changedBox) return;
    
    // 提取通道号
    QString boxName = changedBox->objectName();
    int channelNum = 1;
    if (boxName.startsWith("checkBox_")) {
        channelNum = boxName.mid(9).toInt();
    }
    
    QString channelName = QString("CH%1").arg(channelNum);
    QString action = changedBox->isChecked() ? "打开" : "关闭";
    QString timestamp = QDateTime::currentDateTime().toString("yyyy-MM-dd hh:mm:ss");
    
    // 构建日志消息
    QString logMessage = QString("[%1] %2了 %3").arg(timestamp, action, channelName);
    
    // 添加到界面文本显示区域
    ui->textEditOutput->append(logMessage);
    
    // 写入日志文件
    logToFile(logMessage);
    
    // 更新状态显示
    updateStatusDisplay();
}
