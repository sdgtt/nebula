import datetime
import logging
import os
import pathlib
import random
import re
import string
import subprocess
import time

import fabric
from fabric import Connection

import nebula.errors as ne
import nebula.helper as helper
from nebula.common import utils

log = logging.getLogger(__name__)


class network(utils):
    def __init__(
        self,
        dutip=None,
        dutusername=None,
        dutpassword=None,
        dhcp=None,
        nic=None,
        nicip=None,
        yamlfilename=None,
        board_name=None,
    ):
        props = ["dutip", "dutusername", "dutpassword", "dhcp", "nic", "nicip"]
        for prop in props:
            setattr(self, prop, None)
        self.update_defaults_from_yaml(
            yamlfilename, __class__.__name__, board_name=board_name
        )
        for prop in props:
            if eval(prop) is not None:
                setattr(self, prop, eval(prop))
        # Set sane defaults if everything still blank
        if not self.dutusername:
            self.dutusername = "root"
        if not self.dutpassword:
            self.dutpassword = "analog"
        if not self.dhcp:
            self.dhcp = False
        self.ssh_timeout = 30
        self.board_name = board_name

    def ping_board(self, tries=10):
        """Ping board and check if any received

        return: True non-zero received, False zero received
        """
        log.info("Checking for board through ping")
        out = ""
        pinged = False
        for p in range(tries):
            try:
                ping = subprocess.Popen(
                    ["ping", "-c", "4", self.dutip],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                out, error = ping.communicate()
                if "0 received" in str(out):
                    raise Exception("Ping failed")
                pinged = True
                break
            except Exception:
                log.warn("Retrying ping")
                time.sleep(3)

        return pinged

    def check_ssh(self):
        """SSH to board board and check if its possible to run any command

        return: True working ssh, False non-working ssh
        """
        retries = 3
        for t in range(retries):
            try:
                log.info("Checking for board through SSH")
                result = fabric.Connection(
                    self.dutusername + "@" + self.dutip,
                    connect_kwargs={"password": self.dutpassword},
                ).run(
                    "uname -a",
                    hide=True,
                    timeout=self.ssh_timeout,
                    pty=True,
                    in_stream=False,
                )
                break
            except Exception as ex:
                log.warning("Exception raised: " + str(ex))
                time.sleep(3)
                if t >= (retries - 1):
                    raise Exception("SSH Failed")
        return result.failed

    def check_board_booted(self):
        """Check if board has network activity with ping, then check SSH working
        This function raises exceptions on failures
        """
        if not self.ping_board():
            raise Exception("Board not booted")
        else:
            logging.info("PING PASSED")

        if self.check_ssh():
            raise Exception("SSH failing")
        else:
            logging.info("SSH PASSED")

    def reboot_board(self, bypass_sleep=False):
        """Reboot board over SSH, otherwise raise exception"""
        log.info("Rebooting board over SSH")
        # Try to reboot board with SSH if possible
        retries = 3
        for t in range(retries):
            try:
                result = fabric.Connection(
                    self.dutusername + "@" + self.dutip,
                    connect_kwargs={"password": self.dutpassword},
                ).run("/sbin/reboot", hide=False)
                if result.ok:
                    print("Rebooting board with SSH")
                    if not bypass_sleep:
                        time.sleep(30)
                    break
                else:
                    # Use PDU
                    raise Exception("PDU reset not implemented yet")

            except Exception as ex:
                log.warning("Exception raised: " + str(ex))
                time.sleep(3)
                if t >= (retries - 1):
                    raise Exception("Exception occurred during SSH Reboot", str(ex))

    def run_ssh_command(
        self,
        command,
        ignore_exceptions=False,
        retries=1,
        show_log=True,
        print_result_to_file=True,
    ):
        result = None
        filename = None
        for t in range(retries):
            log.info(
                "ssh command:" + command + " to " + self.dutusername + "@" + self.dutip
            )
            try:
                result = fabric.Connection(
                    self.dutusername + "@" + self.dutip,
                    connect_kwargs={"password": self.dutpassword},
                ).run(
                    command,
                    hide=True,
                    timeout=self.ssh_timeout,
                    pty=True,
                    in_stream=False,
                )
                if result.failed:
                    raise Exception("Failed to run command:", command)

                if print_result_to_file:
                    filename = datetime.datetime.now().strftime("%Y%m%d%H%M%S")

                if show_log and result.stdout:
                    log.info("result stdout begin -------------------------------")
                    log.info(f"{result.stdout}")
                    log.info("result stdout end -------------------------------")
                    if print_result_to_file:
                        with open(f"{self.board_name}_out_{filename}.log", "w") as f:
                            f.write(result.stdout)

                if show_log and result.stderr:
                    log.info("result stderr begin -------------------------------")
                    log.info(f"{result.stderr}")
                    log.info("result stderr end -------------------------------")
                    if print_result_to_file:
                        with open(f"{self.board_name}_err_{filename}.log", "w") as f:
                            f.write(result.stderr)
                break
            except Exception as ex:
                log.warning("Exception raised: " + str(ex))
                if not ignore_exceptions:
                    time.sleep(3)
                    if t >= (retries - 1):
                        raise Exception("SSH Failed: " + str(ex))

        return result

    def copy_file_to_remote(self, src, dest):
        retries = 3
        log.info("Copying file to remote: " + src)
        for t in range(retries):
            try:
                Connection(
                    self.dutusername + "@" + self.dutip,
                    connect_kwargs={"password": self.dutpassword},
                ).put(src, remote=dest)
            except Exception as ex:
                log.warning("Exception raised: " + str(ex))
                time.sleep(3)
                if t >= (retries - 1):
                    raise ne.SSHError

    def update_boot_partition(
        self,
        bootbinpath=None,
        uimagepath=None,
        devtreepath=None,
        extlinux_path=None,
        scr_path=None,
        preloader_path=None,
    ):
        """update_boot_partition:
        Update boot files on existing card which from remote files
        """
        log.info("Updating boot files over SSH")
        try:
            self.run_ssh_command("ls /tmp/sdcard")
            dir_exists = True
        except Exception:
            log.info("Existing /tmp/sdcard directory not found. Will need to create it")
            dir_exists = False
        if dir_exists:
            try:
                log.info("Trying to unmounting directory")
                self.run_ssh_command("umount /tmp/sdcard")
            except Exception:
                log.info("Unmount failed... Likely not mounted")
                pass
        else:
            self.run_ssh_command("mkdir /tmp/sdcard")
        self.run_ssh_command("mount /dev/mmcblk0p1 /tmp/sdcard")
        if bootbinpath:
            self.copy_file_to_remote(bootbinpath, "/tmp/sdcard/")
        if uimagepath:
            self.copy_file_to_remote(uimagepath, "/tmp/sdcard/")
        if devtreepath:
            self.copy_file_to_remote(devtreepath, "/tmp/sdcard/")
        if extlinux_path:
            self.run_ssh_command("mkdir -p /tmp/sdcard/extlinux")
            self.copy_file_to_remote(extlinux_path, "/tmp/sdcard/extlinux/")
        if scr_path:
            self.copy_file_to_remote(scr_path, "/tmp/sdcard/")
        if preloader_path:
            preloader_file = os.path.basename(preloader_path)
            self.copy_file_to_remote(preloader_path, "/tmp/sdcard/")
            self.run_ssh_command(
                f"dd if=/tmp/sdcard/{preloader_file} of=/dev/mmcblk0p3 bs=512 && sync"
            )
        self.run_ssh_command("sudo reboot", ignore_exceptions=True)

    def update_boot_partition_existing_files(self, subfolder=None):
        """update_boot_partition_existing_files:
        Update boot files on existing card which contains reference
        files in the BOOT partition

        You must specify the subfolder with the BOOT partition to use.
        For example: zynq-zc706-adv7511-fmcdaq2
        """
        log.info("Updating boot files over SSH from SD card itself")
        if not subfolder:
            raise Exception("Must provide a subfolder")
        log.info("Updating boot files over SSH")
        try:
            self.run_ssh_command("ls /tmp/sdcard", retries=1)
            dir_exists = True
        except Exception:
            log.info("Existing /tmp/sdcard directory not found. Will need to create it")
            dir_exists = False
        if dir_exists:
            try:
                log.info("Trying to unmounting directory")
                self.run_ssh_command("umount /tmp/sdcard", retries=1)
            except Exception:
                log.info("Unmount failed... Likely not mounted")
                pass
        else:
            self.run_ssh_command("mkdir /tmp/sdcard", retries=1)

        self.run_ssh_command("mount /dev/mmcblk0p1 /tmp/sdcard")

        # extract needed boot files from the kuiper descriptor file
        h = helper()
        path = pathlib.Path(__file__).parent.absolute()
        descriptor_path = os.path.join(path, "resources", "kuiper.json")
        try:
            self._dl_file("/tmp/sdcard/kuiper.json")
            descriptor_path = "kuiper.json"
        except Exception:
            log.warning("Cannot find project descriptor on target")

        boot_files_path = h.get_boot_files_from_descriptor(descriptor_path, subfolder)

        for boot_file in boot_files_path:
            log.info(f"Copying {boot_file[1]}")
            self.run_ssh_command(f"cp {boot_file[1]} /tmp/sdcard/")

        self.run_ssh_command("sudo reboot", ignore_exceptions=True)

    def _dl_file(self, filename):
        fabric.Connection(
            self.dutusername + "@" + self.dutip,
            connect_kwargs={"password": self.dutpassword},
        ).get(filename)

    def check_dmesg(self, error_on_warnings=False):
        """check_dmesg:
        Download and parse remote board's dmesg log

        return:
            dmesg_log string of dmesg log
            status: 0 if no errors found, 1 otherwise
        """
        tmp_filename_root = "".join(
            random.choice(string.ascii_lowercase) for i in range(16)
        )
        tmp_filename = "/tmp/" + tmp_filename_root
        tmp_filename_err = "/tmp/" + tmp_filename_root + "_err"
        tmp_filename_war = "/tmp/" + tmp_filename_root + "_warn"

        if self.board_name == "pluto" or self.board_name == "m2k":
            with open(tmp_filename_root, "w") as outfile:
                outfile.write(self.run_ssh_command("dmesg").stdout)
            with open(tmp_filename_root + "_warn", "w") as outfile:
                outfile.write(
                    self.run_ssh_command('dmesg -r | { grep "^.4" || true; }').stdout
                )
            with open(tmp_filename_root + "_err", "w") as outfile:
                outfile.write(
                    self.run_ssh_command('dmesg -r | { grep "^.3" || true; }').stdout
                )
        else:
            self.run_ssh_command("dmesg > " + tmp_filename)
            self.run_ssh_command("dmesg -l warn > " + tmp_filename_war)
            self.run_ssh_command("dmesg -l err > " + tmp_filename_err)
            self._dl_file(tmp_filename)
            self._dl_file(tmp_filename_war)
            self._dl_file(tmp_filename_err)

        os.rename(tmp_filename_root, "dmesg.log")
        os.rename(tmp_filename_root + "_warn", "dmesg_warn.log")
        os.rename(tmp_filename_root + "_err", "dmesg_err.log")
        logging.info("dmesg logs collected")

        # Process
        with open("dmesg.log", "r") as f:
            all_log = f.readlines()
        with open("dmesg_warn.log", "r") as f:
            warn_log = f.readlines()
        with open("dmesg_err.log", "r") as f:
            error_log = f.readlines()

        path = pathlib.Path(__file__).parent.absolute()
        res = os.path.join(path, "resources", "err_rejects.txt")
        with open(res) as f:
            error_rejects = f.readlines()
        error_rejects_no_ws = [
            s.replace(" ", "").replace("\n", "") for s in error_rejects
        ]

        error_log_filetered = []
        for i in error_log:
            msg_log = re.sub(r"^\[[\s\.\d]*\] ", "", i)
            log_no_ws = msg_log.replace(" ", "").replace("\n", "")

            if log_no_ws not in error_rejects_no_ws:
                error_log_filetered.append(i)

        with open("dmesg_err_filtered.log", "w") as outfile:
            if error_log_filetered:
                for line in error_log_filetered:
                    outfile.write(line)

        if len(error_log_filetered) > 0:
            log.info("Errors found in dmesg logs")

        logs = {"log": all_log, "warn": warn_log, "error": error_log_filetered}
        return len(error_log_filetered) > 0, logs

    def check_systemd(self, rejects_file=None):
        """Collect and parse remote board's systemd service states.

        Failed units listed in the rejects file are ignored. An empty rejects
        file ignores nothing.

        :param rejects_file: Path to a file with one unit name per line to
            ignore when failed. Defaults to resources/systemd_rejects.txt
        :type rejects_file: str
        :returns: True if failed services were found (False otherwise), and a
            dict with the system state, counts and per-state unit lists
        :rtype: tuple(bool, dict)
        """
        if self.board_name in ("pluto", "m2k"):
            log.info(f"systemd not available on {self.board_name}, skipping check")
            return False, {}

        tmp_filename_root = "".join(
            random.choice(string.ascii_lowercase) for i in range(16)
        )
        tmp_filename_units = "/tmp/" + tmp_filename_root + "_services"
        tmp_filename_enabled = "/tmp/" + tmp_filename_root + "_enabled"

        # Redirect to files so systemctl doesn't see the ssh pty
        # (no colors, no width truncation, no \r\n line endings)
        opts = "--type=service --plain --no-legend --no-pager"
        self.run_ssh_command(
            f"systemctl list-units --all {opts} > {tmp_filename_units}"
        )
        self.run_ssh_command(
            f"systemctl list-unit-files --state=enabled {opts} > {tmp_filename_enabled}"
        )
        # exits non-zero unless state is "running" (e.g. "degraded" when units failed)
        state = self.run_ssh_command(
            "systemctl is-system-running || true",
            show_log=False,
            print_result_to_file=False,
        ).stdout.strip()
        self._dl_file(tmp_filename_units)
        self._dl_file(tmp_filename_enabled)
        self.run_ssh_command(f"rm -f {tmp_filename_units} {tmp_filename_enabled}")

        os.rename(tmp_filename_root + "_services", "systemd_services.log")
        os.rename(tmp_filename_root + "_enabled", "systemd_enabled.log")
        logging.info("systemd logs collected")

        # Process
        with open("systemd_services.log", "r") as f:
            units_out = f.read()
        with open("systemd_enabled.log", "r") as f:
            enabled_out = f.read()

        units = []
        for line in units_out.splitlines():
            fields = line.split(None, 4)
            if len(fields) < 4:
                continue
            unit, load, active, sub = fields[:4]
            units.append(
                {"unit": unit, "load": load, "active": active, "sub": sub, "line": line}
            )
        enabled = [s.split()[0] for s in enabled_out.splitlines() if s.strip()]

        failed = [u for u in units if u["active"] == "failed"]
        inactive = [
            u for u in units if u["active"] == "inactive" and u["load"] != "not-found"
        ]

        # Ignore known failures listed in systemd_rejects.txt (empty file: ignore nothing)
        if not rejects_file:
            path = pathlib.Path(__file__).parent.absolute()
            rejects_file = os.path.join(path, "resources", "systemd_rejects.txt")
        with open(rejects_file) as f:
            systemd_rejects = [s.strip() for s in f if s.strip()]
        ignored = [u for u in failed if u["unit"] in systemd_rejects]
        failed = [u for u in failed if u["unit"] not in systemd_rejects]

        # TODO: required services per board need config generation / Netbox
        # changes; excluded for now
        # required_services = []
        # active_units = {u["unit"] for u in units if u["active"] == "active"}
        # missing_required = [s for s in required_services if s not in active_units]

        counts = {
            "active": sum(u["active"] == "active" for u in units),
            "running": sum(u["sub"] == "running" for u in units),
            "inactive": len(inactive),
            "failed": len(failed),
            "ignored": len(ignored),
            "not_found": sum(u["load"] == "not-found" for u in units),
            "enabled": len(enabled),
        }

        with open("systemd_failed.log", "w") as outfile:
            outfile.writelines(u["line"] + "\n" for u in failed)
        with open("systemd_inactive.log", "w") as outfile:
            outfile.writelines(u["line"] + "\n" for u in inactive)

        log.info(
            f"systemd state={state} " + " ".join(f"{k}={v}" for k, v in counts.items())
        )
        if failed:
            log.info("Failed systemd services: " + ", ".join(u["unit"] for u in failed))
        if ignored:
            log.info(
                "Ignored known failed systemd services: "
                + ", ".join(u["unit"] for u in ignored)
            )

        logs = {
            "state": state,
            "counts": counts,
            "units": units,
            "failed": failed,
            "ignored": ignored,
            "inactive": inactive,
            "enabled": enabled,
        }
        return len(failed) > 0, logs

    def run_diagnostics(self):
        """run_diagnostics:
        execute and download adi_diagnostic report

        return:
            status: 0 if no errors found, 1 otherwise
        """
        # check if can connect to board
        self.check_board_booted()
        report_file_name = self.board_name + "_diag_report.tar.bz2"
        # execute adi_diagnostic_report
        result = self.run_ssh_command(
            "adi_diagnostic_report --file-name {}".format(report_file_name)
        )
        if not result.ok:
            raise Exception("Running diagnostics failed")

        # fetch file
        self._dl_file(report_file_name)
        log.info("Diagnostic report {} collected".format(report_file_name))

    def verify_checksum(self, file_path, reference, algo="sha256"):
        if algo == "sha256":
            ssh_command = 'python3 -c "import hashlib;'
            ssh_command += f" print(hashlib.sha256(open('{file_path}', 'rb').read()).hexdigest())\""
            result = self.run_ssh_command(
                command=ssh_command, print_result_to_file=False, show_log=False
            )
            if not reference == result.stdout.strip():
                raise Exception(
                    f"Checksum does not match for {file_path}:\
                         Ref: {reference} Actual: {result.stdout.strip()}"
                )
