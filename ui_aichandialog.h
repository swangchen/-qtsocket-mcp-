/********************************************************************************
** Form generated from reading UI file 'aichandialog.ui'
**
** Created by: Qt User Interface Compiler version 6.7.3
**
** WARNING! All changes made in this file will be lost when recompiling UI file!
********************************************************************************/

#ifndef UI_AICHANDIALOG_H
#define UI_AICHANDIALOG_H

#include <QtCore/QVariant>
#include <QtWidgets/QAbstractButton>
#include <QtWidgets/QApplication>
#include <QtWidgets/QCheckBox>
#include <QtWidgets/QDialog>
#include <QtWidgets/QDialogButtonBox>
#include <QtWidgets/QGroupBox>
#include <QtWidgets/QLabel>
#include <QtWidgets/QTextEdit>

QT_BEGIN_NAMESPACE

class Ui_AichanDialog
{
public:
    QDialogButtonBox *buttonBox;
    QGroupBox *groupBox;
    QCheckBox *checkBox;
    QCheckBox *checkBox_2;
    QCheckBox *checkBox_3;
    QCheckBox *checkBox_4;
    QGroupBox *groupBox_2;
    QCheckBox *checkBox_5;
    QCheckBox *checkBox_6;
    QCheckBox *checkBox_7;
    QCheckBox *checkBox_8;
    QTextEdit *textEditOutput;
    QLabel *labelStatus;

    void setupUi(QDialog *aichanDialog)
    {
        if (aichanDialog->objectName().isEmpty())
            aichanDialog->setObjectName("aichanDialog");
        aichanDialog->resize(486, 610);
        buttonBox = new QDialogButtonBox(aichanDialog);
        buttonBox->setObjectName("buttonBox");
        buttonBox->setGeometry(QRect(120, 500, 341, 32));
        buttonBox->setOrientation(Qt::Orientation::Horizontal);
        buttonBox->setStandardButtons(QDialogButtonBox::StandardButton::Cancel|QDialogButtonBox::StandardButton::Ok);
        groupBox = new QGroupBox(aichanDialog);
        groupBox->setObjectName("groupBox");
        groupBox->setGeometry(QRect(120, 160, 241, 80));
        checkBox = new QCheckBox(groupBox);
        checkBox->setObjectName("checkBox");
        checkBox->setGeometry(QRect(20, 40, 41, 19));
        checkBox_2 = new QCheckBox(groupBox);
        checkBox_2->setObjectName("checkBox_2");
        checkBox_2->setGeometry(QRect(70, 40, 41, 19));
        checkBox_3 = new QCheckBox(groupBox);
        checkBox_3->setObjectName("checkBox_3");
        checkBox_3->setGeometry(QRect(120, 40, 41, 19));
        checkBox_4 = new QCheckBox(groupBox);
        checkBox_4->setObjectName("checkBox_4");
        checkBox_4->setGeometry(QRect(180, 40, 41, 19));
        groupBox_2 = new QGroupBox(aichanDialog);
        groupBox_2->setObjectName("groupBox_2");
        groupBox_2->setGeometry(QRect(120, 260, 241, 80));
        checkBox_5 = new QCheckBox(groupBox_2);
        checkBox_5->setObjectName("checkBox_5");
        checkBox_5->setGeometry(QRect(20, 40, 41, 19));
        checkBox_6 = new QCheckBox(groupBox_2);
        checkBox_6->setObjectName("checkBox_6");
        checkBox_6->setGeometry(QRect(70, 40, 41, 19));
        checkBox_7 = new QCheckBox(groupBox_2);
        checkBox_7->setObjectName("checkBox_7");
        checkBox_7->setGeometry(QRect(120, 40, 41, 19));
        checkBox_8 = new QCheckBox(groupBox_2);
        checkBox_8->setObjectName("checkBox_8");
        checkBox_8->setGeometry(QRect(180, 40, 41, 19));
        textEditOutput = new QTextEdit(aichanDialog);
        textEditOutput->setObjectName("textEditOutput");
        textEditOutput->setGeometry(QRect(20, 360, 441, 120));
        textEditOutput->setReadOnly(true);
        labelStatus = new QLabel(aichanDialog);
        labelStatus->setObjectName("labelStatus");
        labelStatus->setGeometry(QRect(20, 20, 441, 31));
        labelStatus->setAlignment(Qt::AlignmentFlag::AlignCenter);

        retranslateUi(aichanDialog);
        QObject::connect(buttonBox, &QDialogButtonBox::accepted, aichanDialog, qOverload<>(&QDialog::accept));
        QObject::connect(buttonBox, &QDialogButtonBox::rejected, aichanDialog, qOverload<>(&QDialog::reject));

        QMetaObject::connectSlotsByName(aichanDialog);
    } // setupUi

    void retranslateUi(QDialog *aichanDialog)
    {
        aichanDialog->setWindowTitle(QCoreApplication::translate("AichanDialog", "AI\351\200\232\351\201\223\351\200\211\346\213\251\345\231\250", nullptr));
        groupBox->setTitle(QCoreApplication::translate("AichanDialog", "GroupBox", nullptr));
        checkBox->setText(QCoreApplication::translate("AichanDialog", "ch1", nullptr));
        checkBox_2->setText(QCoreApplication::translate("AichanDialog", "ch2", nullptr));
        checkBox_3->setText(QCoreApplication::translate("AichanDialog", "ch3", nullptr));
        checkBox_4->setText(QCoreApplication::translate("AichanDialog", "ch4", nullptr));
        groupBox_2->setTitle(QCoreApplication::translate("AichanDialog", "GroupBox", nullptr));
        checkBox_5->setText(QCoreApplication::translate("AichanDialog", "ch5", nullptr));
        checkBox_6->setText(QCoreApplication::translate("AichanDialog", "ch6", nullptr));
        checkBox_7->setText(QCoreApplication::translate("AichanDialog", "ch7", nullptr));
        checkBox_8->setText(QCoreApplication::translate("AichanDialog", "ch8", nullptr));
        textEditOutput->setPlaceholderText(QCoreApplication::translate("AichanDialog", "\351\200\232\351\201\223\347\212\266\346\200\201\345\260\206\346\230\276\347\244\272\345\234\250\350\277\231\351\207\214...", nullptr));
        labelStatus->setText(QCoreApplication::translate("AichanDialog", "\347\255\211\345\276\205\346\223\215\344\275\234...", nullptr));
    } // retranslateUi

};

namespace Ui {
    class AichanDialog: public Ui_AichanDialog {};
} // namespace Ui

QT_END_NAMESPACE

#endif // UI_AICHANDIALOG_H
