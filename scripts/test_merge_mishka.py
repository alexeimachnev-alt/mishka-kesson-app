import json
import sqlite3
import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import db_layer
from merge_mishka import merge


class MergeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.crm, self.render, self.out = [Path(tmp.name)/s for s in ("crm.db","render.db","shared.db")]
        for path, n in [(self.crm,14),(self.render,5)]:
            with patch.object(db_layer,"DB_PATH",str(path)), patch.object(db_layer,"_INITIALIZED",False), \
                    patch.object(db_layer,"_migrate_legacy_json_if_needed"):
                db_layer.init_db_and_migrate()
                for i in range(n):
                    uid=str(max(2,i))
                    data=dict(id=uid,password=path.name,token="expired",role="client")
                    self.sql(path,"insert into users(email,user_id,payload_json) values (?,?,?)",
                             (f"test{i}@example.org",uid,json.dumps(data)))
                self.sql(path,"insert into auth_sessions values ('x','a','1','client',1,2,0)")
        for i in range(3):
            self.sql(self.render,"insert into orders(order_id,payload_json) values (?,?)",
                     (str(i),json.dumps({"items":[i]})))

    def sql(self,path,sql,args=()):
        with closing(sqlite3.connect(path)) as db,db:
            return db.execute(sql,args).fetchall()

    def test_archive(self):
        archive=self.render.with_suffix(".zip")
        with zipfile.ZipFile(archive,"w") as z:
            z.write(self.render,"mishka.db")
        self.assertEqual(merge(self.crm,archive,(0,14),(3,5)),(3,14))
        crm_zip = self.crm.with_suffix(".zip")
        with zipfile.ZipFile(crm_zip, "w") as z:
            z.write(self.crm, "mishka.db")
        self.assertEqual(merge(crm_zip,archive,(0,14),(3,5)),(3,14))
        self.assertEqual(merge(self.crm,archive,(0,14),(3,5),self.out),(3,14))
        self.assertEqual(self.sql(self.out,"select * from orders"),self.sql(self.render,"select * from orders"))
        self.assertEqual(self.sql(self.out,"select * from auth_sessions"),[])
        self.assertTrue(self.sql(self.crm,"select * from auth_sessions"))
        for (data,) in self.sql(self.out,"select payload_json from users"):
            self.assertNotIn("token",json.loads(data))
            self.assertEqual(json.loads(data)["password"],"crm.db")
        with self.assertRaises(FileExistsError):
            merge(self.crm,archive,(0,14),(3,5),self.crm)
        self.assertEqual(self.sql(self.crm,"select * from orders"),[])

    def test_conflicts(self):
        for sql in ["update users set role='owner'", "alter table users add column extra text",
                    "update users set phone='89990000000'"]:
            with self.subTest(sql=sql):
                clone=self.render.with_suffix(".copy"+str(len(sql)))
                with closing(sqlite3.connect(self.render)) as src, closing(sqlite3.connect(clone)) as dst:
                    src.backup(dst)
                self.sql(clone,sql)
                with self.assertRaises(ValueError):
                    merge(self.crm,clone,(0,14),(3,5),self.out)
                self.assertFalse(self.out.exists())
        with self.assertRaises(ValueError):
            merge(self.crm,self.render,(0,14),(4,5),self.out)
        self.sql(self.crm,"insert into orders(order_id,payload_json) values ('1','{}')")
        with self.assertRaisesRegex(ValueError,"orders"):
            merge(self.crm,self.render,(1,14),(3,5),self.out)

    def test_new_user_and_link(self):
        self.sql(self.render,"insert into users(email,user_id,payload_json) values ('new@example.org','22','{}')")
        self.sql(self.render,"insert into account_links(link_id,email,telegram_id) values ('a','new@example.org','99')")
        self.assertEqual(merge(self.crm,self.render,(0,14),(3,6),self.out),(3,15))
        self.assertEqual(self.sql(self.out,"select telegram_id from account_links"),[('99',)])


if __name__=="__main__":
    unittest.main()
