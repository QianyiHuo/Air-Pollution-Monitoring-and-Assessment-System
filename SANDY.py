from PyQt5 import uic
import PyQt5.QtWidgets as QtWidgets
import pandas as pd
import urllib.request
from urllib import error
import datetime
from threading import  Thread
from PyQt5.QtCore import pyqtSignal,QObject
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.figure import Figure
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import numpy as np
from matplotlib import font_manager
from matplotlib import rcParams
import seaborn as sns
import os
import cartopy.crs as ccrs
from cartopy.mpl.ticker import LongitudeFormatter, LatitudeFormatter
from cartopy.io import shapereader as shpreader
from matplotlib.colors import ListedColormap
import matplotlib as mpl
from PyQt5.QtGui import  QIcon
from PyQt5.QtWidgets import QWidget, QComboBox, QLineEdit, QListView
from PyQt5.QtGui import QStandardItemModel, QStandardItem, QMouseEvent
from PyQt5.Qt import Qt
def show_text(function):
    def wrapped(self, *args, **kwargs):
        if self.vars["showTextLock"]:
            self.vars["showTextLock"] = False
            result = function(self, *args, **kwargs)
            items = self.get_selected()
            l = len(items)
            l_ = self.vars["listViewModel"].rowCount() - 1
            self.vars["listViewModel"].item(0).setCheckState(
                Qt.Checked if l == l_ else Qt.Unchecked if l == 0 else Qt.PartiallyChecked)
            self.vars["lineEdit"].setText(
                "全选(不推荐)" if l == l_ else "无选择" if l == 0 else ";".join((item.text() for item in items)))
            self.vars["showTextLock"] = True
        else:
            result = function(self, *args, **kwargs)
        return result
 
    return wrapped
 
 
class QComboCheckBox(QComboBox):
    class MyListView(QListView):
        def __init__(self, parent: QWidget = None, vars=None):
            super().__init__(parent)
            self.vars = vars
 
        def mousePressEvent(self, event: QMouseEvent):
            self.vars["lock"] = False
            super().mousePressEvent(event)
 
        def mouseDoubleClickEvent(self, event: QMouseEvent):
            self.vars["lock"] = False
            super().mouseDoubleClickEvent(event)
 
    def __init__(self, parent: QWidget = None):
        super().__init__(parent)
        self.vars = dict()
        self.vars["lock"] = True
        self.vars["showTextLock"] = True
        # 装饰器锁，避免批量操作时重复改变lineEdit的显示
        self.vars["lineEdit"] = QLineEdit(self)
        self.vars["lineEdit"].setReadOnly(True)
        self.vars["listView"] = self.MyListView(self, self.vars)
        self.vars["listViewModel"] = QStandardItemModel(self)
        self.setModel(self.vars["listViewModel"])
        self.setView(self.vars["listView"])
        self.setLineEdit(self.vars["lineEdit"])
 
        self.activated.connect(self.__show_selected)
 
        self.add_item("(全选)")
 
    def count(self):
        # 返回子项数
        return super().count() - 1
 
    @show_text
    def add_item(self, text: "str"):
        # 根据文本添加子项
        item = QStandardItem()
        item.setText(text)
        item.setCheckable(True)
        item.setCheckState(Qt.Checked)
        self.vars["listViewModel"].appendRow(item)
 
    @show_text
    def add_items(self, texts: "tuple or list"):
        # 根据文本列表添加子项
        for text in texts:
            self.add_item(text)
 
    @show_text
    def clear_items(self):
        # 清空所有子项
        self.vars["listViewModel"].clear()
        self.add_item("(全选)")
 
    def find_index(self, index: "int"):
        # 根据索引查找子项
        return self.vars["listViewModel"].item(index if index < 0 else index + 1)
 
    def find_indexs(self, indexs: "tuple or list"):
        # 根据索引列表查找子项
        return [self.find_index(index) for index in indexs]
 
    def find_text(self, text: "str"):
        # 根据文本查找子项
        tempList = self.vars["listViewModel"].findItems(text)
        tempList.pop(0) if tempList and tempList[0].row() == 0 else tempList
        return tempList
 
    def find_texts(self, texts: "tuple or list"):
        # 根据文本列表查找子项
        return {text: self.find_text(text) for text in texts}
 
    def get_text(self, index: "int"):
        # 根据索引返回文本
        return self.vars["listViewModel"].item(index if index < 0 else index + 1).text()
 
    def get_texts(self, indexs: "tuple or list"):
        # 根据索引列表返回文本
        return [self.get_text(index) for index in indexs]
 
    def change_text(self, index: "int", text: "str"):
        # 根据索引改变某一子项的文本
        self.vars["listViewModel"].item(index if index < 0 else index + 1).setText(text)
 
    @show_text
    def select_index(self, index: "int", state: "bool" = True):
        # 根据索引选中子项，state=False时为取消选中
        self.vars["listViewModel"].item(index if index < 0 else index + 1).setCheckState(
            Qt.Checked if state else Qt.Unchecked)
 
    @show_text
    def select_indexs(self, indexs: "tuple or list", state: "bool" = True):
        # 根据索引列表选中子项，state=False时为取消选中
        for index in indexs:
            self.select_index(index, state)
 
    @show_text
    def select_text(self, text: "str", state: "bool" = True):
        # 根据文本选中子项，state=False时为取消选中
        for item in self.find_text(text):
            item.setCheckState(Qt.Checked if state else Qt.Unchecked)
 
    @show_text
    def select_texts(self, texts: "tuple or list", state: "bool" = True):
        # 根据文本列表选中子项，state=False时为取消选中
        for text in texts:
            self.select_text(text, state)
 
    @show_text
    def select_reverse(self):
        # 反转选择
        if self.vars["listViewModel"].item(0).checkState() == Qt.Unchecked:
            self.select_all()
        elif self.vars["listViewModel"].item(0).checkState() == Qt.Checked:
            self.select_clear()
        else:
            for row in range(1, self.vars["listViewModel"].rowCount()):
                self.__select_reverse(row)
 
    def __select_reverse(self, row: "int"):
        item = self.vars["listViewModel"].item(row)
        item.setCheckState(Qt.Unchecked if item.checkState() == Qt.Checked else Qt.Checked)
 
    @show_text
    def select_all(self):
        # 全选
        for row in range(0, self.vars["listViewModel"].rowCount()):
            self.vars["listViewModel"].item(row).setCheckState(Qt.Checked)
 
    @show_text
    def select_clear(self):
        # 全不选
        for row in range(0, self.vars["listViewModel"].rowCount()):
            self.vars["listViewModel"].item(row).setCheckState(Qt.Unchecked)
 
    @show_text
    def remove_index(self, index: "int"):
        # 根据索引移除子项
        return self.vars["listViewModel"].takeRow(index if index < 0 else index + 1)
 
    @show_text
    def remove_indexs(self, indexs: "tuple or list"):
        # 根据索引列表移除子项
        return [self.remove_index(index) for index in sorted(indexs, reverse=True)]
 
    @show_text
    def remove_text(self, text: "str"):
        # 根据文本移除子项
        items = self.find_text(text)
        indexs = [item.row() for item in items]
        return [self.vars["listViewModel"].takeRow(index) for index in sorted(indexs, reverse=True)]
 
    @show_text
    def remove_texts(self, texts: "tuple or list"):
        # 根据文本列表移除子项
        return {text: self.remove_text(text) for text in texts}
 
    def get_selected(self):
        # 获取当前选择的子项
        items = list()
        for row in range(1, self.vars["listViewModel"].rowCount()):
            item = self.vars["listViewModel"].item(row)
            if item.checkState() == Qt.Checked:
                items.append(item)
        return items
 
    def is_all(self):
        # 判断是否是全选
        return True if self.vars["listViewModel"].item(0).checkState() == Qt.Checked else False
 
    def sort(self, order=Qt.AscendingOrder):
        # 排序，默认正序
        self.vars["listViewModel"].sort(0, order)
 
    @show_text
    def __show_selected(self, index):
        if not self.vars["lock"]:
            if index == 0:
                if self.vars["listViewModel"].item(0).checkState() == Qt.Checked:
                    self.select_clear()
                else:
                    self.select_all()
            else:
                self.__select_reverse(index)
 
            self.vars["lock"] = True
 
    def hidePopup(self):
        if self.vars["lock"]:
            super().hidePopup()
config = {
"font.family":'serif',
"font.size": 15,
"mathtext.fontset":'stix',
"font.serif": ['Times New Roman'],}
rcParams.update(config)


def get_cities():
    df=pd.read_excel("data/station.xlsx")
    df=df[~df["城市"].duplicated()]
    cities=df["城市"].values
    return cities

def leap_year(yy):
    if (yy%4==0 and yy%100!=0):
        return True
    elif (yy%100==0 and yy%400==0):
        return True
    else:
        return False
# 信号库
class SignalStore(QObject):
    # 定义信号
    progress_update1 = pyqtSignal(int)
    progress_update2 = pyqtSignal(int)
    progress_update3 = pyqtSignal(int)
    progress_update4 = pyqtSignal(int)
    progress_update5 = pyqtSignal(int)
    progress_update6 = pyqtSignal(int)

    draw_signal=pyqtSignal()
    data_critical1=pyqtSignal()
    net_critical1=pyqtSignal()
    data_critical2=pyqtSignal()
    net_critical2=pyqtSignal()
    data_critical3=pyqtSignal()
    net_critical3=pyqtSignal()
    data_critical4=pyqtSignal()
    net_critical4=pyqtSignal()
    data_critical5=pyqtSignal()
    net_critical5=pyqtSignal()
    data_critical6=pyqtSignal()
    net_critical6=pyqtSignal()
so = SignalStore()    
        
class Page0(QtWidgets.QWidget):
    # 初始化页面代码
    def __init__(self):
        super().__init__()
        self.ui = uic.loadUi("ui/page0.ui")
        

                    
class Page1(QtWidgets.QWidget):
    # 单日分析_PM10浓度时间变化_城市各站逐时
    def __init__(self):
        super().__init__()
        #设置时间地点spinbox和时间逻辑
        self.ui = uic.loadUi("ui/page1.ui")
        now_time=datetime.datetime.now()
        self.ui.year.setRange(2015,now_time.year)
        self.ui.month.setRange(1,12)
        self.ui.day.setRange(1,31)
        self.ui.city.addItems(get_cities())
        self.ui.year.valueChanged.connect(self.set_time1)
        self.ui.month.valueChanged.connect(self.set_time2)
        #设置进度条
        self.ui.progressBar.setVisible(False)
        self.ui.progressBar.setRange(0,5)
        # 连接信号到处理的slot函数
        so.progress_update1.connect(self.setProgress1)
        so.data_critical1.connect(self.show_box_1)
        so.net_critical1.connect(self.show_box1_1)
        #设置图像窗口堆叠
        self.ui.glo_plt_figure = QtWidgets.QStackedLayout(self.ui.groupBox_fig)
        #设置按钮下载数据
        self.ongoing=False
        self.ui.button.clicked.connect(self.handleCalc)
        self.ongoing=False
    
    def set_time1(self):
        now_time=datetime.datetime.now()
        yy=self.ui.year.value()
        if yy==now_time.year:
            self.ui.month.setRange(1,
                (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
        else:
            self.ui.month.setRange(1,12)
    def set_time2(self):
        now_time=datetime.datetime.now()
        yy=self.ui.year.value()
        mm=self.ui.month.value()
        if (yy!=now_time.year or mm!=now_time.month):
            if (mm==2 and leap_year(yy)):
                self.ui.day.setRange(1,29)
            elif (mm==2 and leap_year(yy)==False):
                self.ui.day.setRange(1,28)
            if (mm in [1,3,5,7,8,10,12]):
                self.ui.day.setRange(1,31)
            elif (mm in [4,6,9,11]):
                self.ui.day.setRange(1,30)
        else:
            self.ui.month.setRange(1,
                (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
            if mm==now_time.month:
                self.ui.day.setRange(1,
                    (datetime.datetime.now()+datetime.timedelta(days=-1)).day)

    def handleCalc(self):
        def show_fig():
            self.ui.F = MyFigure(width=14,height=6,)
            if self.ui.box_grid.isChecked():
                grid=True
            else:
                grid=False
            if self.ui.box_line.isChecked():
                line=True
            else:
                line=False
            yy=self.ui.year.value()
            mm=self.ui.month.value()
            dd=self.ui.day.value()
            cctt=self.ui.city.currentText()
            self.ui.F.draw1(yy,mm,dd,cctt,grid,line)

            self.ui.glo_plt_figure.insertWidget(0,self.ui.F)
            self.ui.glo_plt_figure.setCurrentIndex(0)
            self.ongoing=False
            so.progress_update1.emit(5)
            self.ui.progressBar.setVisible(False)
        
        def workerThreadFunc():        
            self.ongoing=True
            self.ui.progressBar.setVisible(True)
            yy=self.ui.year.value()
            mm=self.ui.month.value()
            dd=self.ui.day.value()
            if len(str(dd))==1:
                url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm)+"0"+str(dd)+".csv"
                file="data/"+str(yy)+"0"+str(mm)+"0"+str(dd)+".csv"
            else:
                url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm)+str(dd)+".csv"
                file="data/"+str(yy)+"0"+str(mm)+str(dd)+".csv"
            so.progress_update1.emit(1)
            if os.path.exists(file)==False:
                try:
                    urllib.request.urlretrieve(url_page,file)                
                except error.URLError as e:
                    if hasattr(e, 'code'):
                        print("HTTPError")
                        print(e.code)
                        so.data_critical1.emit()
                        self.ui.progressBar.setVisible(False)
                        self.ongoing=False
                    elif hasattr(e, 'reason'):
                        print("URLError")
                        print(e.reason)
                        so.net_critical1.emit()
                        self.ui.progressBar.setVisible(False)
                        self.ongoing=False
            so.progress_update1.emit(2)
            so.draw_signal.emit()
        #任务进行时，禁止再次启动进程
        if self.ongoing:
            QtWidgets.QMessageBox.warning(self.ui,'警告','任务进行中，请等待完成')
            return
        #多线程操作
        worker=Thread(target=workerThreadFunc)
        worker.start()
        #绘图
        so.draw_signal.connect(show_fig)




    def setProgress1(self,value):
         self.ui.progressBar.setValue(value)
    def show_box_1(self):
         QtWidgets.QMessageBox.critical(self.ui,'错误','该日数据不存在，请重新选择日期')
    def show_box1_1(self):
         QtWidgets.QMessageBox.critical(self.ui,'错误','请检查网络连接')
   
class Page2(QtWidgets.QWidget):
    # 单日分析_PM10浓度时间变化_多城市逐时
    def __init__(self):
        super().__init__()
        #设置时间地点spinbox和时间逻辑
        self.ui = uic.loadUi("ui/page2.ui")
        self.ui.citybox=QComboCheckBox()
        self.ui.stackedLayout=QtWidgets.QStackedLayout(self.ui.comboBox)
        self.ui.stackedLayout.addWidget(self.ui.citybox)
        now_time=datetime.datetime.now()
        self.ui.year.setRange(2015,now_time.year)
        self.ui.month.setRange(1,12)
        self.ui.day.setRange(1,31)
        self.ui.citybox.addItems(get_cities())
        self.ui.year.valueChanged.connect(self.set_time1)
        self.ui.month.valueChanged.connect(self.set_time2)
        #设置进度条
        self.ui.progressBar.setVisible(False)
        self.ui.progressBar.setRange(0,5)
        # 连接信号到处理的slot函数
        so.progress_update2.connect(self.setProgress2)
        so.data_critical2.connect(self.show_box_2)
        so.net_critical2.connect(self.show_box1_2)
        #设置图像窗口堆叠
        self.ui.glo_plt_figure = QtWidgets.QStackedLayout(self.ui.groupBox_fig)
        #设置按钮下载数据
        self.ongoing=False
        self.ui.button.clicked.connect(self.handleCalc)
        self.ongoing=False
    

    def set_time1(self):
        now_time=datetime.datetime.now()
        yy=self.ui.year.value()
        if yy==now_time.year:
            self.ui.month.setRange(1,
                (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
        else:
            self.ui.month.setRange(1,12)
        

    def set_time2(self):
        now_time=datetime.datetime.now()
        yy=self.ui.year.value()
        mm=self.ui.month.value()
        if (yy!=now_time.year or mm!=now_time.month):
            if (mm==2 and leap_year(yy)):
                self.ui.day.setRange(1,29)
            elif (mm==2):
                self.ui.day.setRange(1,28)
            if (mm in [1,3,5,7,8,10,12]):
                self.ui.day.setRange(1,31)
            elif (mm in [4,6,9,11]):
                self.ui.day.setRange(1,30)
        else:
            self.ui.month.setRange(1,
                (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
            if mm==now_time.month:
                self.ui.day.setRange(1,
                    (datetime.datetime.now()+datetime.timedelta(days=-1)).day)

    def handleCalc(self):
        def show_fig():
            self.ui.F = MyFigure(width=14,height=6,)
            if self.ui.box_grid.isChecked():
                grid=True
            else:
                grid=False
            if self.ui.box_line.isChecked():
                line=True
            else:
                line=False
            yy=self.ui.year.value()
            mm=self.ui.month.value()
            dd=self.ui.day.value()
            cctt= self.ui.citybox.currentText()
            if cctt=='无选择':
                QtWidgets.QMessageBox.warning(self.ui,'警告','请选择城市')
                self.ongoing=False
                self.ui.progressBar.setVisible(False)
                return
            elif cctt=='全选(不推荐)':
                cctt=get_cities()
            else:
                cctt=cctt.split(';')
            self.ui.F.draw2(yy,mm,dd,cctt,grid,line)
            self.ui.glo_plt_figure.insertWidget(0,self.ui.F)
            self.ui.glo_plt_figure.setCurrentIndex(0)
            self.ongoing=False
            so.progress_update2.emit(5)
            self.ui.progressBar.setVisible(False)
        
        def workerThreadFunc():        
            self.ongoing=True
            self.ui.progressBar.setVisible(True)
            yy=self.ui.year.value()
            mm=self.ui.month.value()
            dd=self.ui.day.value()
            if len(str(dd))==1:
                url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm)+"0"+str(dd)+".csv"
                file="data/"+str(yy)+"0"+str(mm)+"0"+str(dd)+".csv"
            else:
                url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm)+str(dd)+".csv"
                file="data/"+str(yy)+"0"+str(mm)+str(dd)+".csv"
            so.progress_update2.emit(1)
            if os.path.exists(file)==False:
                try:
                    urllib.request.urlretrieve(url_page,file)                
                except error.URLError as e:
                    if hasattr(e, 'code'):
                        print("HTTPError")
                        print(e.code)
                        so.data_critical2.emit()
                        self.ui.progressBar.setVisible(False)
                        self.ongoing=False
                    elif hasattr(e, 'reason'):
                        print("URLError")
                        print(e.reason)
                        so.net_critical2.emit()
                        self.ui.progressBar.setVisible(False)
                        self.ongoing=False
            so.progress_update2.emit(2)
            so.draw_signal.emit()

        #任务进行时，禁止再次启动进程
        if self.ongoing:
            QtWidgets.QMessageBox.warning(self.ui,'警告','任务进行中，请等待完成')
            return
        #多线程操作
        worker=Thread(target=workerThreadFunc)
        worker.start()
        #绘图
        so.draw_signal.connect(show_fig)



    def setProgress2(self,value):
         self.ui.progressBar.setValue(value)
    def show_box_2(self):
         QtWidgets.QMessageBox.critical(self.ui,'错误','该日数据不存在，请重新选择日期')
    def show_box1_2(self):
         QtWidgets.QMessageBox.critical(self.ui,'错误','请检查网络连接')

class Page3(QtWidgets.QWidget):
    # 单日分析_PM10浓度时间变化_多城市逐时
    def __init__(self):
        super().__init__()
        #设置时间地点spinbox和时间逻辑
        self.ui = uic.loadUi("ui/page3.ui")
        now_time=datetime.datetime.now()
        self.ui.year.setRange(2015,now_time.year)
        self.ui.month.setRange(1,12)
        self.ui.day.setRange(1,31)
        self.ui.hour.setRange(0,23)
        self.ui.year.valueChanged.connect(self.set_time1)
        self.ui.month.valueChanged.connect(self.set_time2)
        #设置进度条
        self.ui.progressBar.setVisible(False)
        self.ui.progressBar.setRange(0,5)
        # 连接信号到处理的slot函数
        so.progress_update3.connect(self.setProgress3)
        so.data_critical3.connect(self.show_box_3)
        so.net_critical3.connect(self.show_box1_3)
        #设置图像窗口堆叠
        self.ui.glo_plt_figure = QtWidgets.QStackedLayout(self.ui.groupBox_fig)
        #设置按钮下载数据
        self.ongoing=False
        self.ui.button.clicked.connect(self.handleCalc)
        self.ongoing=False
    

    def set_time1(self):
        now_time=datetime.datetime.now()
        yy=self.ui.year.value()
        if yy==now_time.year:
            self.ui.month.setRange(1,
                (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
        else:
            self.ui.month.setRange(1,12)

    def set_time2(self):
        now_time=datetime.datetime.now()
        yy=self.ui.year.value()
        mm=self.ui.month.value()
        if (yy!=now_time.year or mm!=now_time.month):
            if (mm==2 and leap_year(yy)):
                self.ui.day.setRange(1,29)
            elif (mm==2):
                self.ui.day.setRange(1,28)
            if (mm in [1,3,5,7,8,10,12]):
                self.ui.day.setRange(1,31)
            elif (mm in [4,6,9,11]):
                self.ui.day.setRange(1,30)
        else:
            self.ui.month.setRange(1,
                (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
            if mm==now_time.month:
                self.ui.day.setRange(1,
                    (datetime.datetime.now()+datetime.timedelta(days=-1)).day)

    def handleCalc(self):
        def show_fig():
            self.ui.F = MyFigure(width=10,height=10,)
            yy=self.ui.year.value()
            mm=self.ui.month.value()
            dd=self.ui.day.value()
            hh=self.ui.hour.value()
            self.ui.F.draw3(yy,mm,dd,hh)
            self.ui.glo_plt_figure.insertWidget(0,self.ui.F)
            self.ui.glo_plt_figure.setCurrentIndex(0)
            self.ongoing=False
            so.progress_update3.emit(5)
            self.ui.progressBar.setVisible(False)
        
        def workerThreadFunc():        
            self.ongoing=True
            self.ui.progressBar.setVisible(True)
            yy=self.ui.year.value()
            mm=self.ui.month.value()
            dd=self.ui.day.value()
            if len(str(dd))==1:
                url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm)+"0"+str(dd)+".csv"
                file="data/"+str(yy)+"0"+str(mm)+"0"+str(dd)+".csv"
            else:
                url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm)+str(dd)+".csv"
                file="data/"+str(yy)+"0"+str(mm)+str(dd)+".csv"
            so.progress_update3.emit(1)
            if os.path.exists(file)==False:
                try:
                    urllib.request.urlretrieve(url_page,file)                
                except error.URLError as e:
                    if hasattr(e, 'code'):
                        print("HTTPError")
                        print(e.code)
                        so.data_critical3.emit()
                        self.ui.progressBar.setVisible(False)
                        self.ongoing=False
                    elif hasattr(e, 'reason'):
                        print("URLError")
                        print(e.reason)
                        so.net_critical3.emit()
                        self.ui.progressBar.setVisible(False)
                        self.ongoing=False
            so.progress_update3.emit(2)
            so.draw_signal.emit()
        #任务进行时，禁止再次启动进程
        if self.ongoing:
            QtWidgets.QMessageBox.warning(self.ui,'警告','任务进行中，请等待完成')
            return
        #多线程操作
        worker=Thread(target=workerThreadFunc)
        worker.start()
        #绘图
        so.draw_signal.connect(show_fig)

    def setProgress3(self,value):
         self.ui.progressBar.setValue(value)
    def show_box_3(self):
         QtWidgets.QMessageBox.critical(self.ui,'错误','该日数据不存在，请重新选择日期')
    def show_box1_3(self):
         QtWidgets.QMessageBox.critical(self.ui,'错误','请检查网络连接')

class Page4(QtWidgets.QWidget):
    # 单日分析_PM10浓度时间变化_多城市逐时
    def __init__(self):
        super().__init__()
        #设置时间地点spinbox和时间逻辑
        self.ui = uic.loadUi("ui/page4.ui")
        now_time=datetime.datetime.now()
        self.ui.year.setRange(2015,now_time.year)
        self.ui.month.setRange(1,12)
        self.ui.day.setRange(1,31)
        self.ui.year.valueChanged.connect(self.set_time1)
        self.ui.month.valueChanged.connect(self.set_time2)
        #设置进度条
        self.ui.progressBar.setVisible(False)
        self.ui.progressBar.setRange(0,5)
        # 连接信号到处理的slot函数
        so.progress_update4.connect(self.setProgress4)
        so.data_critical4.connect(self.show_box_4)
        so.net_critical4.connect(self.show_box1_4)
        #设置图像窗口堆叠
        self.ui.glo_plt_figure = QtWidgets.QStackedLayout(self.ui.groupBox_fig)
        #设置按钮下载数据
        self.ongoing=False
        self.ui.button.clicked.connect(self.handleCalc)
        self.ongoing=False
    

    def set_time1(self):
        now_time=datetime.datetime.now()
        yy=self.ui.year.value()
        if yy==now_time.year:
            self.ui.month.setRange(1,
                (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
        else:
            self.ui.month.setRange(1,12)


    def set_time2(self):#!!!
        now_time=datetime.datetime.now()
        yy=self.ui.year.value()
        mm=self.ui.month.value()
        if (yy!=now_time.year or mm!=now_time.month):
            if (mm==2 and leap_year(yy)):
                self.ui.day.setRange(1,29)
            elif (mm==2):
                self.ui.day.setRange(1,28)
            if (mm in [1,3,5,7,8,10,12]):
                self.ui.day.setRange(1,31)
            elif (mm in [4,6,9,11]):
                self.ui.day.setRange(1,30)
        else:
            self.ui.month.setRange(1,
                (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
            if mm==now_time.month:
                self.ui.day.setRange(1,
                    (datetime.datetime.now()+datetime.timedelta(days=-1)).day)

    def handleCalc(self):
        def show_fig():
            self.ui.F = MyFigure(width=10,height=10,)
            yy=self.ui.year.value()
            mm=self.ui.month.value()
            dd=self.ui.day.value()
            self.ui.F.draw4(yy,mm,dd)
            self.ui.glo_plt_figure.insertWidget(0,self.ui.F)
            self.ui.glo_plt_figure.setCurrentIndex(0)
            self.ongoing=False
            so.progress_update4.emit(5)
            self.ui.progressBar.setVisible(False)
        
        def workerThreadFunc():        
            self.ongoing=True
            self.ui.progressBar.setVisible(True)
            yy=self.ui.year.value()
            mm=self.ui.month.value()
            dd=self.ui.day.value()
            if len(str(dd))==1:
                url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm)+"0"+str(dd)+".csv"
                file="data/"+str(yy)+"0"+str(mm)+"0"+str(dd)+".csv"
            else:
                url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm)+str(dd)+".csv"
                file="data/"+str(yy)+"0"+str(mm)+str(dd)+".csv"
            so.progress_update4.emit(1)
            if os.path.exists(file)==False:
                try:
                    urllib.request.urlretrieve(url_page,file)
                except error.URLError as e:
                    if hasattr(e, 'code'):
                        print("HTTPError")
                        print(e.code)
                        so.data_critical4.emit()
                        self.ui.progressBar.setVisible(False)
                        self.ongoing=False
                    elif hasattr(e, 'reason'):
                        print("URLError")
                        print(e.reason)
                        so.net_critical4.emit()
                        self.ui.progressBar.setVisible(False)
                        self.ongoing=False
            so.progress_update4.emit(2)
            so.draw_signal.emit()
        #任务进行时，禁止再次启动进程
        if self.ongoing:
            QtWidgets.QMessageBox.warning(self.ui,'警告','任务进行中，请等待完成')
            return
        #多线程操作
        worker=Thread(target=workerThreadFunc)
        worker.start()
        so.draw_signal.connect(show_fig)

        #绘图
    def setProgress4(self,value):
         self.ui.progressBar.setValue(value)
    def show_box_4(self):
         QtWidgets.QMessageBox.critical(self.ui,'错误','该日数据不存在，请重新选择日期')
    def show_box1_4(self):
         QtWidgets.QMessageBox.critical(self.ui,'错误','请检查网络连接')

class Page5(QtWidgets.QWidget):
    # 单日分析_PM10浓度时间变化_多城市逐时
    def __init__(self):
        super().__init__()
        #设置时间地点spinbox和时间逻辑
        self.ui = uic.loadUi("ui/page5.ui")
        self.ui.citybox=QComboCheckBox()
        self.ui.stackedLayout=QtWidgets.QStackedLayout(self.ui.comboBox)
        self.ui.stackedLayout.addWidget(self.ui.citybox)
        now_time=datetime.datetime.now()
        self.ui.year.setRange(2015,now_time.year)
        self.ui.month.setRange(1,12)
        self.ui.citybox.addItems(get_cities())
        self.ui.year.valueChanged.connect(self.set_time1)
        #设置进度条
        self.ui.progressBar.setVisible(False)
        self.ui.progressBar.setRange(0,10)
        # 连接信号到处理的slot函数
        so.progress_update5.connect(self.setProgress5)
        so.data_critical5.connect(self.show_box_5)
        so.net_critical5.connect(self.show_box1_5)
        #设置图像窗口堆叠
        self.ui.glo_plt_figure = QtWidgets.QStackedLayout(self.ui.groupBox_fig)
        #设置按钮下载数据
        self.ongoing=False
        self.ui.button.clicked.connect(self.handleCalc)
        self.ongoing=False
    
    def set_time1(self):
        now_time=datetime.datetime.now()
        yy=self.ui.year.value()
        if yy==now_time.year:
            if (datetime.datetime.now()).month==1:
                self.ui.month.setRange(1,1)
            else:
                self.ui.month.setRange(1,(datetime.datetime.now()).month-1)
        else:
            self.ui.month.setRange(1,12)

    def handleCalc(self):
        def show_fig():
            self.ui.F = MyFigure(width=14,height=6,)
            if self.ui.box_grid.isChecked():
                grid=True
            else:
                grid=False
            if self.ui.box_line.isChecked():
                line=True
            else:
                line=False
            yy=self.ui.year.value()
            mm=self.ui.month.value()
            cctt= self.ui.citybox.currentText()
            if cctt=='无选择':
                QtWidgets.QMessageBox.warning(self.ui,'警告','请选择城市')
                self.ongoing=False
                self.ui.progressBar.setVisible(False)
                return
            elif cctt=='全选(不推荐)':
                cctt=get_cities()
            else:
                cctt=cctt.split(';')
            yy=self.ui.year.value()
            mm=self.ui.month.value()
            if (mm==2 and leap_year(yy)):
                d_max=29
            elif (mm==2):
                d_max=28
            if (mm in [1,3,5,7,8,10,12]):
                d_max=31
            elif (mm in [4,6,9,11]):
                d_max=30

            self.ui.F.draw5(yy,mm,d_max,cctt,grid,line)
            self.ui.glo_plt_figure.insertWidget(0,self.ui.F)
            self.ui.glo_plt_figure.setCurrentIndex(0)
            self.ongoing=False
            so.progress_update5.emit(10)
            self.ui.progressBar.setVisible(False)
        
        def workerThreadFunc():        
            self.ongoing=True
            self.ui.progressBar.setVisible(True)
            yy=self.ui.year.value()
            mm=self.ui.month.value()
            if (mm==2 and leap_year(yy)):
                d_max=29
            elif (mm==2):
                d_max=28
            if (mm in [1,3,5,7,8,10,12]):
                d_max=31
            elif (mm in [4,6,9,11]):
                d_max=30
            so.progress_update5.emit(1)
            for ddd in range(1,d_max+1):
                if ddd==5:
                    so.progress_update5.emit(2)
                elif ddd==10:
                    so.progress_update5.emit(3)
                elif ddd==15:
                    so.progress_update5.emit(4)
                elif ddd==20:
                    so.progress_update5.emit(5)
                elif ddd==25:
                    so.progress_update5.emit(6)
                if len(str(ddd))==1:
                    url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm)+"0"+str(ddd)+".csv"
                    file="data/"+str(yy)+"0"+str(mm)+"0"+str(ddd)+".csv"
                else:
                    url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm)+str(ddd)+".csv"
                    file="data/"+str(yy)+"0"+str(mm)+str(ddd)+".csv"
                if os.path.exists(file)==False:
                    try:
                        urllib.request.urlretrieve(url_page,file)
                    except error.URLError as e:
                        if hasattr(e, 'code'):
                            print("HTTPError")
                            print(e.code)
                            so.data_critical5.emit()
                            self.ui.progressBar.setVisible(False)
                            self.ongoing=False
                            break
                        elif hasattr(e, 'reason'):
                            print("URLError")
                            print(e.reason)
                            so.net_critical5.emit()
                            self.ui.progressBar.setVisible(False)
                            self.ongoing=False
                            break

            so.progress_update5.emit(7)
            so.draw_signal.emit()
        #任务进行时，禁止再次启动进程
        if self.ongoing:
            QtWidgets.QMessageBox.warning(self.ui,'警告','任务进行中，请等待完成')
            return
        QtWidgets.QMessageBox.about(self.ui,'提示','该操作可能需要较长时间，请耐心等待')
        #多线程操作
        worker=Thread(target=workerThreadFunc)
        worker.start()
        so.draw_signal.connect(show_fig)

        #绘图
    def setProgress5(self,value):
         self.ui.progressBar.setValue(value)
    def show_box_5(self):
         QtWidgets.QMessageBox.critical(self.ui,'错误','该月数据不全，请重新选择月份')
    def show_box1_5(self):
         QtWidgets.QMessageBox.critical(self.ui,'错误','请检查网络连接')

class Page6(QtWidgets.QWidget):
    # 单日分析_PM10浓度时间变化_多城市逐时
    def __init__(self):
        super().__init__()
        #设置时间地点spinbox和时间逻辑
        self.ui = uic.loadUi("ui/page6.ui")
        now_time=datetime.datetime.now()
        self.ui.year.setRange(2015,now_time.year)
        self.ui.month1.setRange(1,12)
        self.ui.day1.setRange(1,31)
        self.ui.month2.setRange(1,12)
        self.ui.day2.setRange(1,31)
        self.ui.month2.setEnabled(False)
        self.ui.day2.setEnabled(False)
        self.ui.button2.setEnabled(False)
        self.ui.year.valueChanged.connect(self.set_time1)
        self.ui.month1.valueChanged.connect(self.set_time2)
        self.ui.day1.valueChanged.connect(self.set_time3)
        self.ui.button1.clicked.connect(self.disable)
        self.ui.month2.valueChanged.connect(self.set_time4)

        #设置进度条
        self.ui.progressBar.setVisible(False)
        self.ui.progressBar.setRange(0,5)
        # 连接信号到处理的slot函数
        so.progress_update6.connect(self.setProgress6)
        so.data_critical6.connect(self.show_box_6)
        so.net_critical6.connect(self.show_box1_6)
        #设置图像窗口堆叠
        self.ui.glo_plt_figure = QtWidgets.QStackedLayout(self.ui.groupBox_fig)
        #设置按钮下载数据
        self.ongoing=False
        self.ui.button2.clicked.connect(self.handleCalc)
        self.ongoing=False
    
    def disable(self):
        self.ui.year.setEnabled(False)
        self.ui.month1.setEnabled(False)
        self.ui.day1.setEnabled(False)
        self.ui.button1.setEnabled(False)
        self.ui.month2.setEnabled(True)
        self.ui.day2.setEnabled(True)
        self.ui.button2.setEnabled(True)


    def set_time1(self):
        now_time=datetime.datetime.now()
        yy=self.ui.year.value()
        if yy==now_time.year:
            self.ui.month1.setRange(1,
                (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
            self.ui.month2.setRange(1,
                (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
        else:
            self.ui.month1.setRange(1,12)
    def set_time2(self):#!!!
        now_time=datetime.datetime.now()
        yy=self.ui.year.value()
        mm1=self.ui.month1.value()
        if (yy!=now_time.year or mm1!=now_time.month):
            if (mm1==2 and leap_year(yy)):
                self.ui.day1.setRange(1,29)
            elif (mm1==2):
                self.ui.day1.setRange(1,28)
            if (mm1 in [1,3,5,7,8,10,12]):
                self.ui.day1.setRange(1,31)
            elif (mm1 in [4,6,9,11]):
                self.ui.day1.setRange(1,30)
        else:
            self.ui.month1.setRange(1,#!!!
                (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
            if mm1==now_time.month:
                self.ui.day1.setRange(1,
                    (datetime.datetime.now()+datetime.timedelta(days=-1)).day)
        if mm1==12:
            self.ui.month2.setRange(12,12)
        else:
            self.ui.month2.setRange(mm1,mm1+1)
    
    def set_time3(self):
        now_time=datetime.datetime.now()
        yy=self.ui.year.value()
        dd1=self.ui.day1.value()
        mm1=self.ui.month1.value()
        if (yy!=now_time.year or mm1!=now_time.month):
            if (mm1==2 and leap_year(yy)):
                self.ui.day2.setRange(dd1,29)
            elif (mm1==2):
                self.ui.day2.setRange(dd1,28)
            if (mm1 in [1,3,5,7,8,10,12]):
                self.ui.day2.setRange(dd1,31)
            elif (mm1 in [4,6,9,11]):
                self.ui.day2.setRange(dd1,30)
        else:
            self.ui.month2.setRange(mm1,
                (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
            self.ui.day2.setRange(dd1,
                (datetime.datetime.now()+datetime.timedelta(days=-1)).day)

    def set_time4(self):
        now_time=datetime.datetime.now()
        yy=self.ui.year.value()
        mm1=self.ui.month1.value()
        mm2=self.ui.month2.value()
        dd1=self.ui.day1.value()
        if mm1==mm2: 
            if (yy!=now_time.year or mm2!=now_time.month):
                if (mm2==2 and leap_year(yy)):
                    self.ui.day2.setRange(dd1,29)
                elif (mm2==2):
                    self.ui.day2.setRange(dd1,28)
                if (mm2 in [1,3,5,7,8,10,12]):
                    self.ui.day2.setRange(dd1,31)
                elif (mm2 in [4,6,9,11]):
                    self.ui.day2.setRange(dd1,30)
            else:
                self.ui.month2.setRange(mm1,
                    (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
                if mm2==now_time.month:
                    self.ui.day2.setRange(dd1,
                        (datetime.datetime.now()+datetime.timedelta(days=-1)).day)
        else:
            if (yy!=now_time.year or mm2!=now_time.month):
                if (mm2==2 and leap_year(yy)):
                    self.ui.day2.setRange(1,29)
                elif (mm2==2):
                    self.ui.day2.setRange(1,28)
                if (mm2 in [1,3,5,7,8,10,12]):
                    self.ui.day2.setRange(1,31)
                elif (mm2 in [4,6,9,11]):
                    self.ui.day2.setRange(1,30)
            else:
                self.ui.month2.setRange(mm1,
                    (datetime.datetime.now()+datetime.timedelta(days=-1)).month)
                if mm2==now_time.month:
                    self.ui.day2.setRange(1,
                        (datetime.datetime.now()+datetime.timedelta(days=-1)).day)
    
        

    def handleCalc(self):
        def show_fig():
            self.ui.F = MyFigure(width=10,height=10,)
            yy=self.ui.year.value()
            mm1=self.ui.month1.value()
            dd1=self.ui.day1.value()
            mm2=self.ui.month2.value()
            dd2=self.ui.day2.value()
            self.ui.F.draw6(yy,mm1,mm2,dd1,dd2)
            self.ui.glo_plt_figure.insertWidget(0,self.ui.F)
            self.ui.glo_plt_figure.setCurrentIndex(0)
            self.ongoing=False
            so.progress_update6.emit(5)
            self.ui.progressBar.setVisible(False)
            self.ui.year.setEnabled(True)
            self.ui.month1.setEnabled(True)
            self.ui.day1.setEnabled(True)
            self.ui.button1.setEnabled(True)
            self.ui.month2.setEnabled(False)
            self.ui.day2.setEnabled(False)
            self.ui.button2.setEnabled(False)

        
        def workerThreadFunc():        
            self.ongoing=True
            self.ui.progressBar.setVisible(True)
            yy=self.ui.year.value()
            mm1=self.ui.month1.value()
            dd1=self.ui.day1.value()
            mm2=self.ui.month2.value()
            dd2=self.ui.day2.value()
            
            if mm1==mm2:
                for ddd in range(dd1,dd2+1):

                    if len(str(ddd))==1:
                        url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm1)+"0"+str(ddd)+".csv"
                        file="data/"+str(yy)+"0"+str(mm1)+"0"+str(ddd)+".csv"
                    else:
                        url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm1)+str(ddd)+".csv"
                        file="data/"+str(yy)+"0"+str(mm1)+str(ddd)+".csv"
                    so.progress_update6.emit(1)#!!!
                    if os.path.exists(file)==False:
                        try:
                            urllib.request.urlretrieve(url_page,file)
                        except error.URLError as e:
                            if hasattr(e, 'code'):
                                print("HTTPError")
                                print(e.code)
                                so.data_critical6.emit()
                                self.ui.progressBar.setVisible(False)
                                self.ongoing=False
                                break
                            elif hasattr(e, 'reason'):
                                print("URLError")
                                print(e.reason)
                                so.net_critical6.emit()
                                self.ui.progressBar.setVisible(False)
                                self.ongoing=False
                                break
            else:
                if (mm1==2 and leap_year(yy)):
                    d_max=29
                elif (mm1==2):
                    d_max=28
                if (mm1 in [1,3,5,7,8,10,12]):
                    d_max=31
                elif (mm1 in [4,6,9,11]):
                    d_max=30
                for ddd in range(dd1,d_max+1):
                    if len(str(ddd))==1:
                        url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm1)+"0"+str(ddd)+".csv"
                        file="data/"+str(yy)+"0"+str(mm1)+"0"+str(ddd)+".csv"
                    else:
                        url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm1)+str(ddd)+".csv"
                        file="data/"+str(yy)+"0"+str(mm1)+str(ddd)+".csv"
                    if os.path.exists(file)==False:
                        try:
                            urllib.request.urlretrieve(url_page,file)
                        except error.URLError as e:
                            if hasattr(e, 'code'):
                                print("HTTPError")
                                print(e.code)
                                so.data_critical6.emit()
                                self.ui.progressBar.setVisible(False)
                                self.ongoing=False
                                break
                            elif hasattr(e, 'reason'):
                                print("URLError")
                                print(e.reason)
                                so.net_critical6.emit()
                                self.ui.progressBar.setVisible(False)
                                self.ongoing=False
                                break
                for ddd in range(1,dd2+1):
                    if len(str(ddd))==1:
                        url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm2)+"0"+str(ddd)+".csv"
                        file="data/"+str(yy)+"0"+str(mm2)+"0"+str(ddd)+".csv"
                    else:
                        url_page = "https://quotsoft.net/air/data/china_sites_"+str(yy)+"0"+str(mm2)+str(ddd)+".csv"
                        file="data/"+str(yy)+"0"+str(mm2)+str(ddd)+".csv"
                    so.progress_update6.emit(1)#!!!
                    if os.path.exists(file)==False:
                        try:
                            urllib.request.urlretrieve(url_page,file)
                        except error.URLError as e:
                            if hasattr(e, 'code'):
                                print("HTTPError")
                                print(e.code)
                                so.data_critical6.emit()
                                self.ui.progressBar.setVisible(False)
                                self.ongoing=False
                                break
                            elif hasattr(e, 'reason'):
                                print("URLError")
                                print(e.reason)
                                so.net_critical6.emit()
                                self.ui.progressBar.setVisible(False)
                                self.ongoing=False
                                break

                
            so.progress_update6.emit(2)
            so.draw_signal.emit()
        #任务进行时，禁止再次启动进程
        if self.ongoing:
            QtWidgets.QMessageBox.warning(self.ui,'警告','任务进行中，请等待完成')
            return
        QtWidgets.QMessageBox.about(self.ui,'提示','该操作可能需要较长时间，请耐心等待')
        #多线程操作
        worker=Thread(target=workerThreadFunc)
        worker.start()
        so.draw_signal.connect(show_fig)

        #绘图
    def setProgress6(self,value):
         self.ui.progressBar.setValue(value)
    def show_box_6(self):
         QtWidgets.QMessageBox.critical(self.ui,'错误','该时段数据不全，请重新选择时段')
         self.ui.year.setEnabled(True)
         self.ui.month1.setEnabled(True)
         self.ui.day1.setEnabled(True)
         self.ui.button1.setEnabled(True)
         self.ui.month2.setEnabled(False)
         self.ui.day2.setEnabled(False)
         self.ui.button2.setEnabled(False)
            
    def show_box1_6(self):
         QtWidgets.QMessageBox.critical(self.ui,'错误','请检查网络连接')
         self.ui.year.setEnabled(True)
         self.ui.month1.setEnabled(True)
         self.ui.day1.setEnabled(True)
         self.ui.button1.setEnabled(True)
         self.ui.month2.setEnabled(False)
         self.ui.day2.setEnabled(False)
         self.ui.button2.setEnabled(False)


class MyFigure(FigureCanvas):
    def __init__(self, width, height):
        # 第一步：创建一个创建Figure
        self.fig = Figure(figsize=(width, height))
        # 第二步：在父类中激活Figure窗口
        super(MyFigure, self).__init__(self.fig)  # 此句必不可少，否则不能显示图形

    # 第四步：就是画图，【可以在此类中画，也可以在其它类中画】
    def draw1(self,yy,mm,dd,cctt,grid,line):
        self.ax = self.fig.add_subplot(111)
        if len(str(dd))==1:
            df=pd.read_csv("data/"+str(yy)+"0"+str(mm)+"0"+str(dd)+".csv")
        else:
            df=pd.read_csv("data/"+str(yy)+"0"+str(mm)+str(dd)+".csv")

        df1=df[df['type']=='PM10'].drop(labels=['date','type'], axis=1)
        hour=set(df1['hour'].values)
        diff=set(range(24))-hour
        df1=df1.set_index('hour')
        if diff:
            for k in list(diff):
                df_1 = df1.loc[:k-1, :]
                df_2 = df1.loc[k+1:, :]
                df_add=pd.DataFrame([np.nan]*df1.shape[1])
                df1 = pd.concat([df_1,df_add.T,df_2],axis=0)
                hour.add(k)
                df1=df1.set_index(np.array(list(hour)))
        df1=df1.T
        station=pd.read_excel("data/station.xlsx")
        df1=df1.reset_index()
        df1.columns=['监测点编码']+list(range(24))
        df2=pd.merge(station,df1,on='监测点编码')
        df3=df2[df2['城市']==cctt]
        sta=df3['监测点名称'].values
        n_sta=len(sta)
        so.progress_update1.emit(3)
        cmap = sns.color_palette('gist_ncar',n_sta)
        self.ax.set_xlim(-1,24)
        self.ax.set_xticks(list(range(0,24,2)))
        self.ax.set_xticks(list(range(0,24,1)),minor=True)
        self.ax.set_ylim(0,10100)
        self.ax.set_yticks(range(0,10001,2000),)
        self.ax.set_yticks(np.arange(500,10001-500,500),minor='True')
        self.ax.tick_params(axis='both',labelsize=13,length=8)
        self.ax.tick_params(axis='both',length=4,which='minor')
        for i in range(n_sta):
            self.ax.plot(range(24),np.array(df3.iloc[i,6:].values),marker='o',markersize=4,
                    label=sta[i],c=cmap[i])
            
        so.progress_update1.emit(4)
        lines, labels = self.ax.get_legend_handles_labels()
        if n_sta>=20:
            kk=5
        elif n_sta>=10:
            kk=4
        else:
            kk=2
        self.ax.legend(ncol=int(n_sta/kk),framealpha=0.2,prop={'family':'SimSun','size':13})
        self.ax.set_ylabel("$\mathrm{PM_{10}}$浓度"+'/'+"$\mathrm{({\mu}g·m^{-3}})$",fontsize=18,labelpad=15,
                fontproperties=font_manager.FontProperties(fname=r'C:\Windows\Fonts\simsun.ttc'))
        self.ax.set_xlabel("时刻/（时）",fontsize=18,labelpad=7,
                      fontproperties=font_manager.FontProperties(fname=r'C:\Windows\Fonts\simsun.ttc'))
        self.ax.set_title(str(yy)+"年"+str(mm)+"月"+str(dd)+"日"+cctt+str(n_sta)+"站逐小时$\mathrm{PM_{10}}$浓度",
                 pad=10,fontsize=20,
                 fontproperties=font_manager.FontProperties(fname=r'C:\Windows\Fonts\simsun.ttc'))
        if grid:
            self.ax.grid(True)
        if line:
            self.ax.axhline(1000,0,91,c='r',linestyle='--')
            self.ax.axhline(500,0,91,c='b',linestyle='--')
        
    def draw2(self,yy,mm,dd,cctt,grid,line):
        self.ax = self.fig.add_subplot(111)
        if len(str(dd))==1:
            df=pd.read_csv("data/"+str(yy)+"0"+str(mm)+"0"+str(dd)+".csv")
        else:
            df=pd.read_csv("data/"+str(yy)+"0"+str(mm)+str(dd)+".csv")

        df1=df[df['type']=='PM10'].drop(labels=['date','type'], axis=1)
        n_city=len(cctt)
        cmap = sns.color_palette('gist_ncar',n_city)
        hour=set(df1['hour'].values)
        diff=set(range(24))-hour
        df1=df1.set_index('hour')
        if diff:
            for k in list(diff):
                df_1 = df1.loc[:k-1, :]
                df_2 = df1.loc[k+1:, :]
                df_add=pd.DataFrame([np.nan]*df1.shape[1])
                df1 = pd.concat([df_1,df_add.T,df_2],axis=0)
                hour.add(k)
                df1=df1.set_index(np.array(list(hour)))

        df1=df1.T
        station=pd.read_excel("data/station.xlsx")
        df1=df1.reset_index()
        df1.columns=['监测点编码']+list(range(24))
        df2=pd.merge(station,df1,on='监测点编码')
        conc=[]
        for ii in cctt:
            df3=df2[df2['城市']==ii].loc[:, 0:]
            cmax=df3.max(axis=0)
            conc.append(cmax.values)
        so.progress_update2.emit(3)
        self.ax.set_xlim(-1,24)
        self.ax.set_xticks(list(range(0,24,2)))
        self.ax.set_xticks(list(range(0,24,1)),minor=True)
        self.ax.set_ylim(0,10100)
        self.ax.set_yticks(range(0,10001,2000),)
        self.ax.set_yticks(np.arange(500,10001-500,500),minor='True')
        self.ax.tick_params(axis='both',labelsize=13,length=8)
        self.ax.tick_params(axis='both',length=4,which='minor')

        for i in range(n_city):
            self.ax.plot(range(24),conc[i],marker='o',markersize=4,
                    label=cctt[i],c=cmap[i])
        lines, labels = self.ax.get_legend_handles_labels()
        so.progress_update2.emit(4)
        if n_city>=50:
            kk=20
        elif n_city>=20:
            kk=5
        elif n_city>=10:
            kk=4
        else:
            kk=2
        self.ax.legend(ncol=int(n_city/kk),framealpha=0.2,prop={'family':'SimSun','size':13})
        self.ax.set_ylabel("$\mathrm{PM_{10}}$浓度"+'/'+"$\mathrm{({\mu}g·m^{-3}})$",fontsize=18,labelpad=15,
                fontproperties=font_manager.FontProperties(fname=r'C:\Windows\Fonts\simsun.ttc'))
        self.ax.set_xlabel("时刻/（时）",fontsize=18,labelpad=7,
                      fontproperties=font_manager.FontProperties(fname=r'C:\Windows\Fonts\simsun.ttc'))

        self.ax.set_title(str(yy)+"年"+str(mm)+"月"+str(dd)+"日"+str(n_city)+"市逐小时最大$\mathrm{PM_{10}}$浓度",
                 pad=10,fontsize=20,
                 fontproperties=font_manager.FontProperties(fname=r'C:\Windows\Fonts\simsun.ttc'))
        if grid:
            self.ax.grid(True)
        if line:
            self.ax.axhline(1000,0,91,c='r',linestyle='--')
            self.ax.axhline(500,0,91,c='b',linestyle='--')

    def draw3(self,yy,mm,dd,hh):
        self.ax = self.fig.add_subplot(111,projection=ccrs.PlateCarree())
        cbar=[0.85, 0.24, 0.011, 0.5]
        self.ax2 = self.fig.add_axes(cbar,zorder=4)

        if len(str(dd))==1:
            df=pd.read_csv("data/"+str(yy)+"0"+str(mm)+"0"+str(dd)+".csv")
        else:
            df=pd.read_csv("data/"+str(yy)+"0"+str(mm)+str(dd)+".csv")
        df1=df[df['type']=='PM10'].drop(labels=['date','type'], axis=1)
        hour=set(df1['hour'].values)
        diff=set(range(24))-hour
        df1=df1.set_index('hour')
        if diff:
            for k in list(diff):
                df_1 = df1.loc[:k-1, :]
                df_2 = df1.loc[k+1:, :]
                df_add=pd.DataFrame([np.nan]*df1.shape[1])
                df1 = pd.concat([df_1,df_add.T,df_2],axis=0)
                hour.add(k)
                df1=df1.set_index(np.array(list(hour)))

        df1=df1.T
        station=pd.read_excel("data/station.xlsx")
        df1=df1.reset_index()
        df1.columns=['监测点编码']+list(range(24))
        df2=pd.merge(station,df1,on='监测点编码')
        df3=pd.concat([df2.loc[:,:'纬度'],df2.loc[:,hh]],axis=1)
        so.progress_update3.emit(3)

        [leftlon, rightlon, lowerlat, upperlat]=[70,140,0,55]  
        china_jdx = shpreader.Reader("map/bou2_4l.dbf").geometries()
        self.ax.add_geometries(china_jdx, ccrs.PlateCarree(),facecolor='none', edgecolor='black',zorder = 1)
        self.ax.set_extent([leftlon, rightlon, lowerlat, upperlat],crs=ccrs.PlateCarree())
        self.ax.set_xticks(np.arange(leftlon+5,rightlon+1,10),crs=ccrs.PlateCarree())
        self.ax.set_xticks(np.arange(leftlon+15,rightlon+1,10),minor=True,crs=ccrs.PlateCarree())
        self.ax.set_yticks(np.arange(lowerlat,upperlat+1,10),crs=ccrs.PlateCarree())
        self.ax.set_yticks(np.arange(lowerlat,upperlat+1,10),minor=True,crs=ccrs.PlateCarree())
        self.ax.tick_params(axis='both',length=15,)#width=2
        self.ax.tick_params(axis='both',length=9,which='minor')#width=2,
        lon_formatter = LongitudeFormatter()
        lat_formatter = LatitudeFormatter()
        self.ax.xaxis.set_major_formatter(lon_formatter)
        self.ax.yaxis.set_major_formatter(lat_formatter)
        
        aa=df3[df3[hh]>=2500]
        bb=df3[(df3[hh]<2500)&(df3[hh]>=2000)]
        cc=df3[(df3[hh]<2000)&(df3[hh]>=1500)]
        dd1=df3[(df3[hh]<1500)&(df3[hh]>=1250)]
        ee=df3[(df3[hh]<1250)&(df3[hh]>=1000)]
        ff=df3[(df3[hh]<1000)&(df3[hh]>=500)]
        gg=df3[df3[hh]<500]
        sp=15
        cmap = sns.color_palette("RdYlBu_r",sp)
        cmap = ListedColormap([cmap[0],cmap[2],cmap[9],cmap[10],cmap[11],cmap[12],cmap[13],'darkred'])
        bounds=[50,150,250,500,1000,2000,3000,]
        norm = mpl.colors.BoundaryNorm(bounds,8, extend='both')
        self.ax.set_title(str(yy)+"年"+str(mm)+"月"+str(dd)+"日"+str(hh)+"时$\mathrm{PM_{10}}$浓度分布",
                 pad=10,fontsize=20,
                 fontproperties=font_manager.FontProperties(fname=r'C:\Windows\Fonts\simsun.ttc'))

        ss=25
        h=self.ax.scatter(x=gg['经度'],y=gg['纬度'],c=gg[hh],s=ss,cmap=cmap,
                     zorder=1,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=ff['经度'],y=ff['纬度'],c=ff[hh],s=ss,cmap=cmap,
                     zorder=1,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=ee['经度'],y=ee['纬度'],c=ee[hh],s=ss,cmap=cmap,
                     zorder=2,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=dd1['经度'],y=dd1['纬度'],c=dd1[hh],s=ss,cmap=cmap,
                     zorder=3,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=cc['经度'],y=cc['纬度'],c=cc[hh],s=ss,cmap=cmap,
                     zorder=4,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=bb['经度'],y=bb['纬度'],c=bb[hh],s=ss,cmap=cmap,
                     zorder=5,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=aa['经度'],y=aa['纬度'],c=aa[hh],s=ss,cmap=cmap,
                         zorder=6,norm=norm,transform=ccrs.PlateCarree())
        so.progress_update3.emit(4)

        mpl.colorbar.Colorbar(self.ax2,mappable=h,orientation='vertical',)

    def draw4(self,yy,mm,dd):
        
        self.ax = self.fig.add_subplot(111,projection=ccrs.PlateCarree())
        cbar=[0.85, 0.24, 0.011, 0.5]
        self.ax2 = self.fig.add_axes(cbar,zorder=4)

        if len(str(dd))==1:
            df=pd.read_csv("data/"+str(yy)+"0"+str(mm)+"0"+str(dd)+".csv")
        else:
            df=pd.read_csv("data/"+str(yy)+"0"+str(mm)+str(dd)+".csv")
        df1=df[df['type']=='PM10']
        cmax=df1.max(axis=0,numeric_only=True)[2:]
        cmax=cmax.to_frame().reset_index()
        cmax.index=cmax['index']
        cmax.columns=['监测点编码','浓度']
        station=pd.read_excel("data/station.xlsx")
        df3=pd.merge(station,cmax,on='监测点编码')
        so.progress_update4.emit(3)

        [leftlon, rightlon, lowerlat, upperlat]=[70,140,0,55]  
        china_jdx = shpreader.Reader("map/bou2_4l.dbf").geometries()
        self.ax.add_geometries(china_jdx, ccrs.PlateCarree(),facecolor='none', edgecolor='black',zorder = 1)
        self.ax.set_extent([leftlon, rightlon, lowerlat, upperlat],crs=ccrs.PlateCarree())
        self.ax.set_xticks(np.arange(leftlon+5,rightlon+1,10),crs=ccrs.PlateCarree())
        self.ax.set_xticks(np.arange(leftlon+15,rightlon+1,10),minor=True,crs=ccrs.PlateCarree())
        self.ax.set_yticks(np.arange(lowerlat,upperlat+1,10),crs=ccrs.PlateCarree())
        self.ax.set_yticks(np.arange(lowerlat,upperlat+1,10),minor=True,crs=ccrs.PlateCarree())
        self.ax.tick_params(axis='both',length=15,)#width=2
        self.ax.tick_params(axis='both',length=9,which='minor')#width=2,
        lon_formatter = LongitudeFormatter()
        lat_formatter = LatitudeFormatter()
        self.ax.xaxis.set_major_formatter(lon_formatter)
        self.ax.yaxis.set_major_formatter(lat_formatter)
        
        aa=df3[df3['浓度']>=2500]
        bb=df3[(df3['浓度']<2500)&(df3['浓度']>=2000)]
        cc=df3[(df3['浓度']<2000)&(df3['浓度']>=1500)]
        dd1=df3[(df3['浓度']<1500)&(df3['浓度']>=1250)]
        ee=df3[(df3['浓度']<1250)&(df3['浓度']>=1000)]
        ff=df3[(df3['浓度']<1000)&(df3['浓度']>=500)]
        gg=df3[df3['浓度']<500]
        sp=15
        cmap = sns.color_palette("RdYlBu_r",sp)
        cmap = ListedColormap([cmap[0],cmap[2],cmap[9],cmap[10],cmap[11],cmap[12],cmap[13],'darkred'])
        bounds=[50,150,250,500,1000,2000,3000,]
        norm = mpl.colors.BoundaryNorm(bounds,8, extend='both')
        self.ax.set_title(str(yy)+"年"+str(mm)+"月"+str(dd)+"日最大$\mathrm{PM_{10}}$浓度分布",
                 pad=10,fontsize=20,
                 fontproperties=font_manager.FontProperties(fname=r'C:\Windows\Fonts\simsun.ttc'))

        ss=25
        h=self.ax.scatter(x=gg['经度'],y=gg['纬度'],c=gg['浓度'],s=ss,cmap=cmap,
                     zorder=1,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=ff['经度'],y=ff['纬度'],c=ff['浓度'],s=ss,cmap=cmap,
                     zorder=1,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=ee['经度'],y=ee['纬度'],c=ee['浓度'],s=ss,cmap=cmap,
                     zorder=2,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=dd1['经度'],y=dd1['纬度'],c=dd1['浓度'],s=ss,cmap=cmap,
                     zorder=3,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=cc['经度'],y=cc['纬度'],c=cc['浓度'],s=ss,cmap=cmap,
                     zorder=4,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=bb['经度'],y=bb['纬度'],c=bb['浓度'],s=ss,cmap=cmap,
                     zorder=5,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=aa['经度'],y=aa['纬度'],c=aa['浓度'],s=ss,cmap=cmap,
                         zorder=6,norm=norm,transform=ccrs.PlateCarree())
        so.progress_update4.emit(4)

        mpl.colorbar.Colorbar(self.ax2,mappable=h,orientation='vertical',)


    def draw5(self,yy,mm,d_max,cctt,grid,line):
        self.ax = self.fig.add_subplot(111)
        n_city=len(cctt)
        cmap = sns.color_palette('gist_ncar',n_city)

        if len(str(mm))==1:
            str_mm='0'+str(mm)
        else:
            str_mm=str(mm)
        for i,ii in enumerate(cctt):
            if i==int(n_city/2):
                so.progress_update5.emit(8)
            conc=[]
            for ddd in range(1,d_max+1):
                if len(str(ddd))==1:
                    str_ddd='0'+str(ddd)
                else:
                    str_ddd=str(ddd)
                df=pd.read_csv("data/"+str(yy)+str_mm+str_ddd+".csv")
                df1=df[df['type']=='PM10']
                cmax=df1.max(axis=0,numeric_only=True)[2:]
                cmax=cmax.to_frame().reset_index()
                cmax.columns=['监测点编码','浓度']
                station=pd.read_excel("data/station.xlsx")
                df2=pd.merge(station,cmax,on='监测点编码')
                conc.append(df2[df2['城市']==ii]['浓度'].max())
            self.ax.set_xticks(list(range(1,d_max+1,4)))
            self.ax.set_xticks(list(range(1,d_max+1,1)),minor=True)
            self.ax.set_ylim(0,10100)
            self.ax.set_yticks(range(0,10001,2000),)
            self.ax.set_yticks(np.arange(500,10001-500,500),minor='True')
            self.ax.tick_params(axis='both',labelsize=13,length=8)
            self.ax.tick_params(axis='both',length=4,which='minor')
            self.ax.plot(range(1,d_max+1),conc,marker='o',markersize=4,
                             label=ii,c=cmap[i])
        lines, labels = self.ax.get_legend_handles_labels()
        so.progress_update5.emit(9)#!!!
        if n_city>=50:
            kk=20
        elif n_city>=20:
            kk=5
        elif n_city>=10:
            kk=4
        else:
            kk=2
        self.ax.legend(ncol=int(n_city/kk),framealpha=0.2,prop={'family':'SimSun','size':13})
        self.ax.set_ylabel("$\mathrm{PM_{10}}$浓度"+'/'+"$\mathrm{({\mu}g·m^{-3}})$",fontsize=18,labelpad=15,
                fontproperties=font_manager.FontProperties(fname=r'C:\Windows\Fonts\simsun.ttc'))
        self.ax.set_xlabel("日期/（日）",fontsize=18,labelpad=7,
                      fontproperties=font_manager.FontProperties(fname=r'C:\Windows\Fonts\simsun.ttc'))

        self.ax.set_title(str(yy)+"年"+str(mm)+"月日最大$\mathrm{PM_{10}}$浓度",
                 pad=10,fontsize=20,
                 fontproperties=font_manager.FontProperties(fname=r'C:\Windows\Fonts\simsun.ttc'))
        if grid:
            self.ax.grid(True)
        if line:
            self.ax.axhline(1000,0,91,c='r',linestyle='--')
            self.ax.axhline(500,0,91,c='b',linestyle='--')



    def draw6(self,yy,mm1,mm2,dd1,dd2):
        self.ax = self.fig.add_subplot(111,projection=ccrs.PlateCarree())
        cbar=[0.85, 0.24, 0.011, 0.5]
        self.ax2 = self.fig.add_axes(cbar,zorder=4)

        if len(str(mm1))==1:
            str_mm1='0'+str(mm1)
        else:
            str_mm1=str(mm1)
        if len(str(mm2))==1:
            str_mm2='0'+str(mm2)
        else:
            str_mm2=str(mm2)
        
        if len(str(dd1))==1:
            str_dd1='0'+str(dd1)
        else:
            str_dd1=str(dd1)
        if mm1==mm2:
            df=pd.read_csv("data/"+str(yy)+str_mm1+str_dd1+".csv")
            df1=df[df['type']=='PM10']
            cmax=df1.max(axis=0,numeric_only=True)[2:]
            cmax=cmax.to_frame().reset_index()
            cmax.columns=['index',str_mm1+str_dd1]
            for ddd in range(dd1+1,dd2+1):
                if len(str(ddd))==1:
                    str_ddd='0'+str(ddd)
                else:
                    str_ddd=str(ddd)
                df=pd.read_csv("data/"+str(yy)+str_mm1+str_ddd+".csv")
                df1=df[df['type']=='PM10']
                cmaxx=df1.max(axis=0,numeric_only=True)[2:]
                cmaxx.columns=['index',str_mm1+str_ddd]
                cmaxx=cmaxx.to_frame().reset_index()
                cmax=pd.merge(cmax,cmaxx,on='index')
            cmax.index=cmax['index']
            mmax=cmax.max(axis=1,numeric_only=True)
            mmax=mmax.to_frame().reset_index()
            mmax.columns=['监测点编码','浓度']
            station=pd.read_excel("data/station.xlsx")
            df3=pd.merge(station,mmax,on='监测点编码')
        else:
            if (mm1==2 and leap_year(yy)):
                d_max=29
            elif (mm1==2):
                d_max=28
            if (mm1 in [1,3,5,7,8,10,12]):
                d_max=31
            elif (mm1 in [4,6,9,11]):
                d_max=30
        
            df=pd.read_csv("data/"+str(yy)+str_mm1+str_dd1+".csv")
            df1=df[df['type']=='PM10']
            cmax=df1.max(axis=0,numeric_only=True)[2:]
            cmax=cmax.to_frame().reset_index()
            cmax.columns=['index',str_mm1+str_dd1]
            for ddd in range(dd1+1,d_max+1):
                if len(str(ddd))==1:
                    str_ddd='0'+str(ddd)
                else:
                    str_ddd=str(ddd)
                df=pd.read_csv("data/"+str(yy)+str_mm1+str_ddd+".csv")
                df1=df[df['type']=='PM10']
                cmaxx=df1.max(axis=0,numeric_only=True)[2:]
                cmaxx.columns=['index',str_mm1+str_ddd]
                cmaxx=cmaxx.to_frame().reset_index()
                cmax=pd.merge(cmax,cmaxx,on='index')
            cmax.index=cmax['index']
            mmax=cmax.max(axis=1,numeric_only=True)
            mmax=mmax.to_frame().reset_index()
            mmax.columns=['监测点编码','浓度1']
            df2_1=mmax
            
            df=pd.read_csv("data/"+str(yy)+str_mm2+"01.csv")
            df1=df[df['type']=='PM10']
            cmax=df1.max(axis=0,numeric_only=True)[2:]
            cmax=cmax.to_frame().reset_index()
            cmax.columns=['index',str_mm2+'01']
            for ddd in range(2,dd2+1):
                if len(str(ddd))==1:
                    str_ddd='0'+str(ddd)
                else:
                    str_ddd=str(ddd)
                df=pd.read_csv("data/"+str(yy)+str_mm2+str_ddd+".csv")
                df1=df[df['type']=='PM10']
                cmaxx=df1.max(axis=0,numeric_only=True)[2:]
                cmaxx.columns=['index',str_mm2+str_ddd]
                cmaxx=cmaxx.to_frame().reset_index()
                cmax=pd.merge(cmax,cmaxx,on='index')
            cmax.index=cmax['index']
            mmax=cmax.max(axis=1,numeric_only=True)
            mmax=mmax.to_frame().reset_index()
            mmax.columns=['监测点编码','浓度2']
            df2_2=mmax
            df2=pd.merge(df2_1,df2_2,on='监测点编码')
            df2['浓度 ']=df2.max(axis=1,numeric_only=True)
            station=pd.read_excel("data/station.xlsx")
            df3=pd.merge(station,df2,on='监测点编码')

        so.progress_update6.emit(3)#!!!

        [leftlon, rightlon, lowerlat, upperlat]=[70,140,0,55]  
        china_jdx = shpreader.Reader("map/bou2_4l.dbf").geometries()
        self.ax.add_geometries(china_jdx, ccrs.PlateCarree(),facecolor='none', edgecolor='black',zorder = 1)
        self.ax.set_extent([leftlon, rightlon, lowerlat, upperlat],crs=ccrs.PlateCarree())
        self.ax.set_xticks(np.arange(leftlon+5,rightlon+1,10),crs=ccrs.PlateCarree())
        self.ax.set_xticks(np.arange(leftlon+15,rightlon+1,10),minor=True,crs=ccrs.PlateCarree())
        self.ax.set_yticks(np.arange(lowerlat,upperlat+1,10),crs=ccrs.PlateCarree())
        self.ax.set_yticks(np.arange(lowerlat,upperlat+1,10),minor=True,crs=ccrs.PlateCarree())
        self.ax.tick_params(axis='both',length=15,)#width=2
        self.ax.tick_params(axis='both',length=9,which='minor')#width=2,
        lon_formatter = LongitudeFormatter()
        lat_formatter = LatitudeFormatter()
        self.ax.xaxis.set_major_formatter(lon_formatter)
        self.ax.yaxis.set_major_formatter(lat_formatter)
        
        aa=df3[df3['浓度']>=2500]
        bb=df3[(df3['浓度']<2500)&(df3['浓度']>=2000)]
        cc=df3[(df3['浓度']<2000)&(df3['浓度']>=1500)]
        dd0=df3[(df3['浓度']<1500)&(df3['浓度']>=1250)]
        ee=df3[(df3['浓度']<1250)&(df3['浓度']>=1000)]
        ff=df3[(df3['浓度']<1000)&(df3['浓度']>=500)]
        gg=df3[df3['浓度']<500]
        sp=15
        cmap = sns.color_palette("RdYlBu_r",sp)
        cmap = ListedColormap([cmap[0],cmap[2],cmap[9],cmap[10],cmap[11],cmap[12],cmap[13],'darkred'])
        bounds=[50,150,250,500,1000,2000,3000,]
        norm = mpl.colors.BoundaryNorm(bounds,8, extend='both')
        self.ax.set_title(str(yy)+"年"+str(mm1)+"月"+str(dd1)+"日$\mathrm{-}$"
                          +str(mm2)+"月"+str(dd2)+"日最大$\mathrm{PM_{10}}$浓度分布",
                 pad=10,fontsize=20,
                 fontproperties=font_manager.FontProperties(fname=r'C:\Windows\Fonts\simsun.ttc'))

        ss=25
        h=self.ax.scatter(x=gg['经度'],y=gg['纬度'],c=gg['浓度'],s=ss,cmap=cmap,
                     zorder=1,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=ff['经度'],y=ff['纬度'],c=ff['浓度'],s=ss,cmap=cmap,
                     zorder=1,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=ee['经度'],y=ee['纬度'],c=ee['浓度'],s=ss,cmap=cmap,
                     zorder=2,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=dd0['经度'],y=dd0['纬度'],c=dd0['浓度'],s=ss,cmap=cmap,
                     zorder=3,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=cc['经度'],y=cc['纬度'],c=cc['浓度'],s=ss,cmap=cmap,
                     zorder=4,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=bb['经度'],y=bb['纬度'],c=bb['浓度'],s=ss,cmap=cmap,
                     zorder=5,norm=norm,transform=ccrs.PlateCarree())
        h=self.ax.scatter(x=aa['经度'],y=aa['纬度'],c=aa['浓度'],s=ss,cmap=cmap,
                         zorder=6,norm=norm,transform=ccrs.PlateCarree())
        so.progress_update6.emit(4)#!!!

        mpl.colorbar.Colorbar(self.ax2,mappable=h,orientation='vertical',)

class MainWin(QtWidgets.QMainWindow):
    #主窗口
    def __init__(self):
        super().__init__()
        self.ui = uic.loadUi("ui/main.ui")
        #导入各分页
        self.ui.page0 = Page0()
        self.ui.page1 = Page1()
        self.ui.page2 = Page2()
        self.ui.page3 = Page3()
        self.ui.page4 = Page4()
        self.ui.page5 = Page5()
        self.ui.page6 = Page6()
        # 设置堆叠布局到frame,并将页面添加到布局中
        self.ui.stackedLayout1 = QtWidgets.QStackedLayout(self.ui.frame)
        self.ui.stackedLayout1.addWidget(self.ui.page0.ui)
        self.ui.stackedLayout1.addWidget(self.ui.page1.ui)
        self.ui.stackedLayout1.addWidget(self.ui.page2.ui)
        self.ui.stackedLayout1.addWidget(self.ui.page3.ui)
        self.ui.stackedLayout1.addWidget(self.ui.page4.ui)
        self.ui.stackedLayout1.addWidget(self.ui.page5.ui)
        self.ui.stackedLayout1.addWidget(self.ui.page6.ui)

        # 执行监听函数
        self.listener()
                                        



    def listener(self):
        self.ui.treeWidget.clicked.connect(self.change_page)


    def change_page(self):

        # 获取当前选中的树节点
        item = self.ui.treeWidget.currentItem()
        if item.text(0) == '城市各站逐时':
            self.ui.stackedLayout1.setCurrentWidget(self.ui.page1.ui)
        elif item.text(0) == '多城市逐时最大':
            self.ui.stackedLayout1.setCurrentWidget(self.ui.page2.ui)
        elif item.text(0) == '全国逐时':
            self.ui.stackedLayout1.setCurrentWidget(self.ui.page3.ui)
        elif item.text(0) == '全国日最大':
            self.ui.stackedLayout1.setCurrentWidget(self.ui.page4.ui)
        elif item.text(0) == '多城市月逐日最大':
            self.ui.stackedLayout1.setCurrentWidget(self.ui.page5.ui)
        elif item.text(0) == '过程全国最大':
            self.ui.stackedLayout1.setCurrentWidget(self.ui.page6.ui)
app = QtWidgets.QApplication([])
app.setWindowIcon(QIcon('image/logo.png'))
stats = MainWin()
stats.ui.show()
app.exec_()
        
        
        
        