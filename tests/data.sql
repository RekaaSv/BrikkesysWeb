-- Testdata for BrikkesysWeb. Tabellene tømmes og fylles på nytt før hver test (se conftest.py).
INSERT INTO races (id,name,racedate) VALUES (213,'NOL TrLøp 8 Gjerdrum','2026-06-04'),(214,'NOL TrLøp 9 Mjaugetjønn','2026-06-11');
INSERT INTO classes (id,name,sortorder,raceid,cource,invoicelevel,timecalculation) VALUES
 (1,'A-kort',1,214,0,33,'3'),(2,'A-lang',2,214,0,5,NULL),(3,'C',3,214,0,NULL,NULL),(4,'N',4,214,0,NULL,NULL),(5,'Løype 1',10,214,1,NULL,NULL),
 (11,'A-kort',1,213,0,NULL,NULL),(12,'Stafett 3 mann',2,213,0,NULL,NULL);
INSERT INTO names (id,name,club,classid,ecardno,startnr,status,starttime,raceid,courceid,time,teamno,legno,invoicelevel) VALUES
 (17159,'Hugo A. Christensen','Notodden OL',1,511460,101,'A','2026-06-11 17:20:00',214,NULL,'00:31:12',NULL,NULL,1),
 (17160,'Martin Aske','Andebu IL',2,520707,102,'A','2026-06-11 17:25:00',214,NULL,'00:45:01',NULL,NULL,1),
 (17161,'Åsmund Kleven','OK Skeidi',2,533325,NULL,'D','2026-06-11 17:23:00',214,NULL,NULL,NULL,NULL,1),
 (17162,'Sveinung Rekaa','Notodden OL',2,518315,NULL,'I','2026-06-11 17:29:00',214,NULL,NULL,NULL,NULL,129),
 (17163,'Nora Wåle Ødegaard','Notodden OL',3,540532,NULL,'W',NULL,214,NULL,NULL,NULL,NULL,1),
 (17164,'Hege Endresen','Notodden OL',3,282589,NULL,'H','2026-06-11 17:32:00',214,NULL,NULL,NULL,NULL,1),
 (17165,'Torgrim Gjestrud','Notodden OL',1,540532,NULL,'I','2026-06-11 17:33:00',214,NULL,NULL,NULL,NULL,1),
 (17166,'Sander Endresen','Notodden OL',4,523692,NULL,'V',NULL,214,NULL,NULL,NULL,NULL,1),
 (17167,'Jonas Ingelstad','Notodden OL',4,282591,NULL,'R','2026-06-11 17:43:00',214,NULL,NULL,NULL,NULL,1),
 (17168,'Arrangør Ukjent','',NULL,1,NULL,'X',NULL,214,NULL,NULL,NULL,NULL,1),
 (17170,'Britt Fossøy','Notodden OL',1,275589,NULL,'N',NULL,214,NULL,NULL,NULL,NULL,1),
 (18000,'Lagløper Én','Notodden OL',12,600001,NULL,'I','2026-06-04 18:00:00',213,5,NULL,1,1,1),
 (18001,'Annen Løper','Gjerdrum IL',11,600002,NULL,'I','2026-06-04 18:05:00',213,NULL,NULL,NULL,NULL,1);
INSERT INTO eventor_personid (bid, eventor_personid) VALUES (17160, 999);
INSERT INTO invoicelevels (bitmask,raceid,name,description,price) VALUES
 (1,214,'P 17-','Påmelding fra 17 år',240),(2,214,'P -16','Påmelding til 16 år',120),
 (4,214,'E 17-','Etteranmelding fra 17 år',120),(8,214,'E -16','Etteranmelding til 16 år',60),
 (16,214,'L','Leiebrikke',30),(32,214,'D1','Ordinær påmeldingskontingent voksen',240),
 (64,214,'D2','Ordinær påmeldingskontingent ungdom',120),(128,214,NULL,NULL,0);
