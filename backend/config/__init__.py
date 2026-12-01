# Pacchetto di configurazione del progetto Django.
# Django vuole il driver "mysqlclient", che sul server della scuola non si può compilare.
# PyMySQL è scritto in Python puro: lo facciamo passare per mysqlclient.
import pymysql

pymysql.version_info = (2, 2, 1, "final", 0)
pymysql.install_as_MySQLdb()
