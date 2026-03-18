#include "mainwindow.h"
#include "aichandialog.h"

#include <QApplication>
#include <QCommandLineParser>
#include <QDebug>
#include <QFile>
#include <QTextStream>
#include <QDateTime>

// 命令行模式：不需要显示GUI，直接执行命令
int runCommandLineMode(int argc, char *argv[])
{
    QCoreApplication app(argc, argv);
    
    QCommandLineParser parser;
    parser.setApplicationDescription("AI通道选择器 - 命令行模式");
    parser.addHelpOption();
    
    // 定义命令行选项
    QCommandLineOption selectOption(QStringList() << "s" << "select",
        "选择指定通道，如: --select 4 或 --select 1,3,5", "channels");
    
    QCommandLineOption allOption(QStringList() << "a" << "all",
        "选择所有通道");
    
    QCommandLineOption clearOption(QStringList() << "c" << "clear",
        "清除所有选择");
    
    QCommandLineOption listOption(QStringList() << "l" << "list",
        "列出当前选择的通道");
    
    QCommandLineOption logOption(QStringList() << "log",
        "指定日志文件路径", "path", "channel_log.txt");
    
    parser.addOption(selectOption);
    parser.addOption(allOption);
    parser.addOption(clearOption);
    parser.addOption(listOption);
    parser.addOption(logOption);
    
    parser.process(app);
    
    // 打开日志文件
    QString logPath = parser.value(logOption);
    QFile logFile(logPath);
    bool logOpened = logFile.open(QIODevice::WriteOnly | QIODevice::Append | QIODevice::Text);
    QTextStream logStream(&logFile);
#if QT_VERSION < QT_VERSION_CHECK(6, 0, 0)
    logStream.setCodec("UTF-8");
#endif
    
    auto logMessage = [&](const QString &msg) {
        QString timestamp = QDateTime::currentDateTime().toString("yyyy-MM-dd hh:mm:ss");
        QString fullMsg = QString("[%1] %2").arg(timestamp, msg);
        qDebug() << fullMsg;
        if (logOpened) {
            logStream << fullMsg << "\n";
            logStream.flush();
        }
    };
    
    // 处理命令
    if (parser.isSet(selectOption)) {
        QString channelsStr = parser.value(selectOption);
        QStringList channels = channelsStr.split(",", Qt::SkipEmptyParts);
        
        logMessage(QString("命令行: 选择通道 %1").arg(channelsStr));
        
        // 这里可以添加实际的硬件控制代码
        // 例如: 通过串口、网络等方式控制硬件
        
        QStringList confirmed;
        for (const QString &ch : channels) {
            bool ok;
            int chNum = ch.trimmed().toInt(&ok);
            if (ok && chNum >= 1 && chNum <= 8) {
                confirmed.append(QString("CH%1").arg(chNum));
            }
        }
        
        if (!confirmed.isEmpty()) {
            logMessage(QString("成功选择: %1").arg(confirmed.join(", ")));
            return 0;
        } else {
            logMessage("错误: 无效的通道号");
            return 1;
        }
    }
    
    if (parser.isSet(allOption)) {
        logMessage("命令行: 选择所有通道 (CH1-CH8)");
        logMessage("成功选择: CH1, CH2, CH3, CH4, CH5, CH6, CH7, CH8");
        return 0;
    }
    
    if (parser.isSet(clearOption)) {
        logMessage("命令行: 清除所有选择");
        logMessage("成功清除所有通道");
        return 0;
    }
    
    if (parser.isSet(listOption)) {
        logMessage("命令行: 查询当前状态");
        // 这里可以从配置文件或硬件读取实际状态
        logMessage("当前选择: 暂无数据 (需要从配置文件读取)");
        return 0;
    }
    
    // 如果没有有效命令，显示帮助
    parser.showHelp(1);
    return 1;
}

int main(int argc, char *argv[])
{
    // 检查是否有命令行参数（除了程序名本身）
    bool hasCommandLineArgs = false;
    for (int i = 1; i < argc; ++i) {
        QString arg = QString::fromLocal8Bit(argv[i]);
        if (arg.startsWith("-")) {
            hasCommandLineArgs = true;
            break;
        }
    }
    
    // 如果有命令行参数，进入命令行模式
    if (hasCommandLineArgs) {
        return runCommandLineMode(argc, argv);
    }
    
    // 否则进入GUI模式
    QApplication a(argc, argv);
    AichanDialog w;
    w.show();
    return a.exec();
}
