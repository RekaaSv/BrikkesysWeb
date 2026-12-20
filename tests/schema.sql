-- Testskjema for BrikkesysWeb. Kolonnene følger Brikkesys sine tabeller (races, classes, names).
-- invoicelevels og eventor_personid er laget ut fra kolonnene som er oppgitt; øvrige Brikkesys-tabeller trengs ikke.
-- ADVARSEL: dette scriptet SLETTER tabellene under. Kjøres bare mot en base som heter *_test.
DROP TABLE IF EXISTS names;
DROP TABLE IF EXISTS classes;
DROP TABLE IF EXISTS races;
DROP TABLE IF EXISTS eventor_personid;
DROP TABLE IF EXISTS invoicelevels;
DROP TABLE IF EXISTS classcource;
CREATE TABLE `races` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `name` varchar(80) NOT NULL DEFAULT '',
  `created` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `racedate` date NOT NULL,
  `timecalculation` char(1) DEFAULT NULL,
  `use_as_database` int DEFAULT '1',
  `globaluraceid` varchar(40) DEFAULT NULL,
  `svr_first_start` datetime DEFAULT NULL,
  `svr_draw_time` datetime DEFAULT NULL,
  `svr_drawplan_changed` datetime DEFAULT NULL,
  `svr_bundle_id` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=214 DEFAULT CHARSET=utf8mb3;
CREATE TABLE `classes` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(80) NOT NULL DEFAULT '',
  `starttime` datetime DEFAULT NULL,
  `sortorder` int unsigned NOT NULL,
  `codes` varchar(255) NOT NULL DEFAULT '',
  `sex` varchar(1) NOT NULL DEFAULT '',
  `raceid` int DEFAULT NULL,
  `changed` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `rearrangeresults` tinyint(1) DEFAULT NULL,
  `rearrangeresult` tinyint(1) DEFAULT NULL,
  `nosort` tinyint(1) DEFAULT NULL,
  `meter` int DEFAULT NULL,
  `invoicelevel` int DEFAULT NULL,
  `timecalculation` varchar(1) DEFAULT NULL,
  `cource` tinyint(1) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2870 DEFAULT CHARSET=utf8mb3;
CREATE TABLE `names` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `changed` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `name` varchar(80) NOT NULL DEFAULT '',
  `club` varchar(80) NOT NULL DEFAULT '',
  `classid` int DEFAULT NULL,
  `preferredClass` varchar(30) DEFAULT NULL,
  `ecardno` int DEFAULT NULL,
  `startnr` int DEFAULT NULL,
  `time` time DEFAULT NULL,
  `milliseconds` decimal(3,0) DEFAULT NULL,
  `status` char(1) NOT NULL,
  `codesandtimes` mediumtext,
  `intime` datetime DEFAULT NULL,
  `readtime` datetime DEFAULT NULL,
  `starttime` datetime DEFAULT NULL,
  `raceid` int DEFAULT NULL,
  `courceid` int DEFAULT NULL,
  `codes` mediumtext,
  `nulltime` datetime DEFAULT NULL,
  `points` int DEFAULT NULL,
  `dsqreason` varchar(255) DEFAULT NULL,
  `timecalculation` char(1) DEFAULT NULL,
  `legno` int DEFAULT NULL,
  `teamno` int DEFAULT NULL,
  `invoicelevel` int DEFAULT '1',
  `email` varchar(80) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `changed` (`changed`)
) ENGINE=InnoDB AUTO_INCREMENT=18211 DEFAULT CHARSET=utf8mb3;
CREATE TABLE `eventor_personid` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `bid` int NOT NULL,
  `eventor_personid` int NOT NULL,
  `eventor_clubid` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
CREATE TABLE `invoicelevels` (
  `id` int NOT NULL AUTO_INCREMENT,
  `bitmask` int NOT NULL,
  `raceid` int NOT NULL,
  `name` varchar(20) DEFAULT NULL,
  `description` varchar(80) DEFAULT NULL,
  `price` decimal(10,2) NOT NULL DEFAULT '0.00',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
CREATE TABLE `classcource` (
  `id` int NOT NULL AUTO_INCREMENT,
  `raceid` int NOT NULL,
  `classid` int NOT NULL,
  `courceid` int DEFAULT NULL,
  `auto_cource_recognition` tinyint(1) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
