"""
WGET Server class.  Interact with a server using WGET protocol
"""

# pylint: disable=super-init-not-called
from CIME.XML.standard_module_setup import *
from CIME.Servers.generic_server import GenericServer
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class WGET(GenericServer):
    def __init__(self, address, user="", passwd=""):
        self._args = "--no-check-certificate "
        if user:
            self._args += "--user {} ".format(user)
        if passwd:
            self._args += "--password {} ".format(passwd)
        self._server_loc = address

    @classmethod
    def wget_login(cls, address, user="", passwd=""):
        args = "--no-check-certificate "
        if user:
            args += "--user {} ".format(user)
        if passwd:
            args += "--password {} ".format(passwd)

        try:
            err, _, errstr = run_cmd(
                "wget {} --spider {}".format(args, address), timeout=60
            )
        except RuntimeError:
            logger.warning(
                "Could not connect to repo '{0}'\nThis is most likely either a proxy, or network issue .".format(
                    address
                )
            )
            return None
        if "Connecting to " in errstr and "... connected" in errstr:
            logger.warning("Connection established with nonzero code %s", err)
        elif err:
            logger.warning(
                "Could not connect to repo '{0}'\n{1}".format(address, errstr)
            )
            return None

        return cls(address, user=user, passwd=passwd)

    def fileexists(self, rel_path):
        full_url = os.path.join(self._server_loc, rel_path)
        stat, out, err = run_cmd("wget {} --spider {}".format(self._args, full_url))

        if stat != 0:
            logging.warning(
                "FAIL: Repo '{}' does not have file '{}'\nReason:{}\n{}\n".format(
                    self._server_loc, full_url, out, err
                )
            )
            return False
        return True

    def getfile(self, rel_path, full_path):
        full_url = os.path.join(self._server_loc, rel_path)
        stat, output, errput = run_cmd(
            "wget {} {} -nc --output-document {}".format(
                self._args, full_url, full_path
            )
        )
        if stat != 0:
            logging.warning(
                "wget failed with output: {} and errput {}\n".format(output, errput)
            )
            # wget puts an empty file if it fails.
            try:
                os.remove(full_path)
            except OSError:
                pass
            return False
        else:
            logging.info("SUCCESS\n")
            return True

    def getdirectory(self, rel_path, full_path):
        full_url = os.path.join(self._server_loc, rel_path)
        # --no-parent confines the recursion to the requested directory;
        # without it wget follows the autoindex link to the parent and walks
        # the whole inputdata tree. -nH and --cut-dirs discard the server's
        # own path components so the directory's contents land at the top of
        # full_path, with any subdirectories below it preserved.
        # This is here right now only due to https://ns16001b.web.sigma2.no/datalake/inputdata/
        # not working as expected. 
        # full_path, with any subdirectories below it preserved.
        # We add *.nc and rpoint* restriction since we only getdirectory for case.stage_refcase.
        cut_dirs = len([p for p in urlparse(full_url).path.split("/") if p])
        stat, output, errput = run_cmd(
            "wget {} -r -N -l inf --no-parent -nH --cut-dirs={} "
            "-A '*.nc,rpointer*' -P {} {}".format(
                self._args, cut_dirs, full_path, full_url + os.sep
            )
        )
        logger.debug(output)
        logger.debug(errput)
        if stat != 0:
            logging.warning(
                "wget failed with output: {} and errput {}\n".format(output, errput)
            )
            # wget puts an empty file if it fails.
            try:
                os.remove(full_path)
            except OSError:
                pass
            return False
        else:
            logging.info("SUCCESS\n")
            return True
