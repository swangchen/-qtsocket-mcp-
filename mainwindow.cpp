#include "mainwindow.h"
#include "ui_mainwindow.h"
#include "aichandialog.h"

MainWindow::MainWindow(QWidget *parent)
    : QMainWindow(parent)
    , ui(new Ui::MainWindow)
{
    ui->setupUi(this);
}

MainWindow::~MainWindow()
{
    delete ui;
}

void MainWindow::on_pushButton_clicked()
{
    AichanDialog dialog(this);
    if (dialog.exec() == QDialog::Accepted) {
        uint32_t result = dialog.getSelectedChannels();
        // 这里可以处理返回的结果
        QString binaryString = QString("0b%1").arg(QString::number(result, 2).rightJustified(8, '0'));
        qDebug() << "Selected channels:" << binaryString;
    }
}