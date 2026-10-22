#! /bin/sh
java -Djava.util.Arrays.useLegacyMergeSort=true -Xmx4G -cp .:lib/ECLA.jar:lib/DTNConsoleConnection.jar core.DTNSim $*

