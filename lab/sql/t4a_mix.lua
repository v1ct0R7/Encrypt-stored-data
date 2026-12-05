-- T4-A sysbench workload for MariaDB: point read / point update mix on table `customer`.
-- Mirrors sql/pg_workload.sql (same operations, autocommit, same mixes). Data are loaded by scripts/load_maria.sh.
-- Options:  --table_size=<rows>   --read_pct=<0..100>
sysbench.cmdline.options = {
   table_size = {"Number of rows in table customer", 200000},
   read_pct   = {"Percentage of read transactions (the rest are updates)", 90}
}

function thread_init()
   drv = sysbench.sql.driver()
   con = drv:connect()
end

function thread_done()
   con:disconnect()
end

function event()
   local id = sysbench.rand.uniform(1, sysbench.opt.table_size)
   if sysbench.rand.uniform(1, 100) <= sysbench.opt.read_pct then
      con:query("SELECT pii FROM customer WHERE id = " .. id)
   else
      -- NOT uniform(-5000, 5000): with a negative bound sysbench returns an unsigned 32-bit wrap-around (e.g. 4294962417)
      local delta = sysbench.rand.uniform(0, 10000) - 5000
      con:query(string.format(
         "UPDATE customer SET pii = CONCAT('SYN-', SUBSTRING(MD5(RAND()), 1, 20)), balance = balance + %d WHERE id = %d",
         delta, id))
   end
end
