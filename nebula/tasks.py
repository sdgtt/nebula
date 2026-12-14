import logging
import os
import time
from operator import truediv

import yaml
from invoke import Collection, task

import nebula

logging.getLogger().setLevel(logging.WARNING)
log = logging.getLogger(__name__)


class MyFilter(logging.Filter):
    def filter(self, record):
        return "nebula" in record.name


LINUX_DEFAULT_PATH = "/etc/default/nebula"
WINDOWS_DEFAULT_PATH = "C:\\nebula\\nebula.yaml"

if os.name in ["nt", "posix"]:
    if os.path.exists(LINUX_DEFAULT_PATH):
        DEFAULT_NEBULA_CONFIG = LINUX_DEFAULT_PATH
    else:
        DEFAULT_NEBULA_CONFIG = WINDOWS_DEFAULT_PATH


def load_yaml(filename):
    with open(filename, "r") as stream:
        configs = yaml.safe_load(stream)
    return configs


#############################################
@task(
    help={
        "img_filename": "The image file (full path) to write to the SD card",
        "target_mux": "SD card mux to use (default: use first mux found)",
        "search_path": "Path to search for muxes (default: /dev/usb-sd-mux)",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def usbmux_write_sdcard_image(
    c,
    img_filename,
    target_mux=None,
    search_path=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Write SD Card image to SD card connected to MUX"""
    mux = nebula.usbmux(
        yamlfilename=yamlfilename,
        board_name=board_name,
        target_mux=target_mux,
    )
    mux.write_img_file_to_sdcard(img_filename)


@task(
    help={
        "bootbin_filename": "The BOOT.BIN file (full path) to write to the SD card",
        "kernel_filename": "The kernel image file (full path) to write to the SD card",
        "devicetree_filename": "The devicetree file (full path) to write to the SD card",
        "update_dt": "Update the device tree file on the SD card necessary for mux+Xilinx",
        "dt_name": "Name of the device tree file to update. Must be system.dtb or devicetree.dtb",
        "mux_mode": "Mode to set the mux to after updates. Defaults to 'dut' Options are: 'host', 'dut', 'off'",
        "target_mux": "SD card mux to use (default: use first mux found)",
        "search_path": "Path to search for muxes (default: /dev/usb-sd-mux)",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def usbmux_update_bootfiles_on_sdcard(
    c,
    bootbin_filename=None,
    kernel_filename=None,
    devicetree_filename=None,
    update_dt=True,
    dt_name=None,
    mux_mode="dut",
    target_mux=None,
    search_path=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Update boot files on SD card connected to MUX co-located on card"""
    if not bootbin_filename and not kernel_filename and not devicetree_filename:
        raise Exception("Must specify at least one file to update")
    mux = nebula.usbmux(
        yamlfilename=yamlfilename,
        board_name=board_name,
        target_mux=target_mux,
        search_path=search_path,
    )
    try:
        mux.update_boot_files_from_sdcard_itself(
            bootbin_loc=bootbin_filename,
            kernel_loc=kernel_filename,
            devicetree_loc=devicetree_filename,
        )
        if update_dt:
            if not dt_name:
                raise Exception("Must specify dt_name [system.dtb or devicetree.dtb]")
            mux.update_devicetree_for_mux(dt_name)
    finally:
        if mux_mode:
            mux.set_mux_mode(mux_mode)


@task(
    help={
        "bootbin_filename": "The BOOT.BIN file (full path) to write to the SD card",
        "kernel_filename": "The kernel image file (full path) to write to the SD card",
        "devicetree_filename": "The devicetree file (full path) to write to the SD card",
        "devicetree_overlay_filename": "The devicetree overlay file (full path) to write to the SD card",
        "devicetree_overlay_config": "The devicetree overlay configuration to be written on /boot/config.txt",
        "update_dt": "Update the device tree file on the SD card necessary for mux+Xilinx",
        "dt_name": "Name of the device tree file to update. Must be system.dtb or devicetree.dtb",
        "mux_mode": "Mode to set the mux to after updates. Defaults to 'dut' Options are: 'host', 'dut', 'off'",
        "target_mux": "SD card mux to use (default: use first mux found)",
        "search_path": "Path to search for muxes (default: /dev/usb-sd-mux)",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def usbmux_update_bootfiles(
    c,
    bootbin_filename=None,
    kernel_filename=None,
    devicetree_filename=None,
    devicetree_overlay_filename=None,
    devicetree_overlay_config=None,
    update_dt=True,
    dt_name=None,
    mux_mode="dut",
    target_mux=None,
    search_path=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Update boot files on SD card connected to MUX from external source"""
    if (
        not bootbin_filename
        and not kernel_filename
        and not devicetree_filename
        and not devicetree_overlay_filename
        and not devicetree_overlay_config
    ):
        raise Exception("Must specify at least one file to update")

    mux = nebula.usbmux(
        yamlfilename=yamlfilename,
        board_name=board_name,
        target_mux=target_mux,
        search_path=search_path,
    )
    try:
        mux.update_boot_files_from_external(
            bootbin_loc=bootbin_filename,
            kernel_loc=kernel_filename,
            devicetree_loc=devicetree_filename,
            devicetree_overlay_loc=devicetree_overlay_filename,
            devicetree_overlay_config_loc=devicetree_overlay_config,
        )
        if update_dt:
            if not dt_name:
                raise Exception("Must specify dt_name [system.dtb or devicetree.dtb]")
            mux.update_devicetree_for_mux(dt_name)
    finally:
        if mux_mode:
            mux.set_mux_mode(mux_mode)


@task(
    help={
        "module_loc": "Location (folder) of module to be copied.",
        "mux_mode": "Mode to set the mux to after updates. Defaults to 'dut' Options are: 'host', 'dut', 'off'",
        "target_mux": "SD card mux to use (default: use first mux found)",
        "search_path": "Path to search for muxes (default: /dev/usb-sd-mux)",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def usbmux_update_modules(
    c,
    module_loc=None,
    mux_mode="dut",
    target_mux=None,
    search_path=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Update module at rootfs on SD card connected to MUX from external source"""
    if not module_loc:
        raise Exception("Must specify module folder path")

    # get base path
    module = os.path.basename(module_loc)
    destination = os.path.join("lib", "modules", module)

    mux = nebula.usbmux(
        yamlfilename=yamlfilename,
        board_name=board_name,
        target_mux=target_mux,
        search_path=search_path,
    )
    try:
        mux.update_rootfs_files_from_external(
            target=module_loc, destination=destination
        )
    finally:
        if mux_mode:
            mux.set_mux_mode(mux_mode)


@task(
    help={
        "mode": "Mode to set mux. Valid are: 'host', 'dut' or 'off'",
        "target_mux": "SD card mux to use (default: use first mux found)",
        "search_path": "Path to search for muxes (default: /dev/usb-sd-mux)",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def usbmux_change_mux_mode(
    c,
    mode,
    target_mux=None,
    search_path=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Change mux mode of USB SD Card mux. Switch between host, dut, off"""
    mux = nebula.usbmux(
        yamlfilename=yamlfilename,
        board_name=board_name,
        target_mux=target_mux,
        search_path=search_path,
    )
    mux.set_mux_mode(mode)


@task(
    help={
        "partition": "To mount and backup target partition. Options: 'boot' (default), 'root'",
        "target_file": "List of target to backup. Can be be iterable i.e --target_file 1 ... --target_file n",
        "backup_loc": "Path in hosts where to backup target files",
        "backup_subfolder": "Path inside backup_loc where to backup target files, will default to random str if set to None",
        "mux_mode": "Mode to set the mux to after updates. Defaults to 'dut' Options are: 'host', 'dut', 'off'",
        "target_mux": "SD card mux to use (default: use first mux found)",
        "search_path": "Path to search for muxes (default: /dev/usb-sd-mux)",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
    iterable=["target_file"],
)
def usbmux_backup_bootfiles(
    c,
    partition="boot",
    target_file=None,
    backup_loc="backup",
    backup_subfolder=None,
    mux_mode="dut",
    target_mux=None,
    search_path=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Backup files from boot and root FS partitions to host"""
    mux = nebula.usbmux(
        yamlfilename=yamlfilename,
        board_name=board_name,
        target_mux=target_mux,
        search_path=search_path,
    )
    try:
        mux.backup_files_to_external(
            partition, target_file, backup_loc, backup_subfolder
        )
    finally:
        if mux_mode:
            mux.set_mux_mode(mux_mode)


usbsdmux = Collection("usbsdmux")
usbsdmux.add_task(usbmux_write_sdcard_image, "write_sdcard_image")
usbsdmux.add_task(usbmux_update_bootfiles_on_sdcard, "update_bootfiles_on_sdcard")
usbsdmux.add_task(usbmux_update_bootfiles, "update_bootfiles")
usbsdmux.add_task(usbmux_update_modules, "update_modules")
usbsdmux.add_task(usbmux_change_mux_mode, "change_mux_mode")
usbsdmux.add_task(usbmux_backup_bootfiles, "backup_bootfiles")

#############################################


@task(
    help={
        "vivado_version": "Set vivado version. Defaults to 2021.2",
        "custom_vivado_path": "Full path to vivado settings64 file. When set ignores vivado version",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def jtag_reboot(
    c,
    vivado_version="2021.2",
    custom_vivado_path=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Reboot board using JTAG"""
    j = nebula.jtag(
        vivado_version=vivado_version,
        custom_vivado_path=custom_vivado_path,
        yamlfilename=yamlfilename,
        board_name=board_name,
    )
    j.restart_board()


jtag = Collection("jtag")
jtag.add_task(jtag_reboot, "reboot")


#############################################
@task(
    help={"filter": "Required substring in design names"},
)
def supported_boards(c, filter=None):
    """Print out list of supported design names"""
    h = nebula.helper()
    h.list_supported_boards(filter)


info = Collection("info")
info.add_task(supported_boards, "supported_boards")


#############################################
@task(
    help={
        "uri": "URI of board running iiod with drivers to check",
        "iio_device_names": "List of IIO driver names to check on board",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def check_iio_devices(
    c,
    uri,
    iio_device_names=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Verify all IIO drivers appear on system as expected.
    Exception is raised otherwise
    """
    d = nebula.driver(yamlfilename=yamlfilename, uri=uri, board_name=board_name)
    d.check_iio_devices()


driver = Collection("driver")
driver.add_task(check_iio_devices, "check_iio_devices")


#############################################
@task(
    help={
        "ip": "IP address of board with gcov enabled kernel",
        "linux_build_dir": "Build directory of kernel",
        "username": "Username of DUT. Defaults to root",
        "password": "Password of DUT. Defaults to analog",
    },
)
def kernel_cov(c, ip, linux_build_dir, username="root", password="analog"):
    """Collect DUT gcov kernel logs and generate html report (Requires lcov to be installed locally)"""
    cov = nebula.coverage(ip, username, password)
    cov.collect_gcov_trackers()
    cov.gen_lcov_html_report(linux_build_dir)


cov = Collection("coverage")
cov.add_task(kernel_cov, "kernel")


#############################################
@task(
    help={
        "release": "Name of release to download. Default is 2019_R1",
    },
)
def download_sdcard(c, release="2019_R1"):
    """Download, verify, and decompress SD card image"""
    d = nebula.downloader()
    d.download_sdcard_release(release)


@task(
    help={
        "board_name": "Board configuration name. Ex: zynq-zc702-adv7511-ad9361-fmcomms2-3",
        "source": "Boot file download source. Options are: local_fs, artifactory, remote.\nDefault: local_fs",
        "source_root": "Location of source boot files. Dependent on source.\nFor artifactory sources this is the domain name",
        "branch": "Name of branches to get related files. Default: release",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "filetype": """Selects type of related files to be downloaded. Options:
                    boot_partition (boot_partition files),
                    hdl_linux (old: separate hdl and linux),
                    noos (no-OS files),
                    microblaze (microblaze files),
                    rpi (rpi files), firmware .
                    Default: boot""",
        "url_template": "Custom URL template for Artifactory sources",
        "cloudsmith_auth": "cloudsmith authentication format: username:token",
        "version": "Version path for Cloudsmith downloads. For firmware: date string or 'latest'. "
        "For boot_partition: full version path used as query prefix, e.g. "
        "'test_boot_files/main/Linux_PRs/pr_3089/2026_01_22-21_26_59'. "
        "When omitted, the latest available build is fetched automatically.",
        "cloudsmith_repo": "Cloudsmith repo slug to download from. REQUIRED for "
        "cloudsmith boot_partition and rpi downloads (e.g. 'sdg-test-boot-files', "
        "'sdg-linux-rpi'); nebula does not infer it.",
        "cloudsmith_marker": "Metadata marker file queried to enumerate builds. "
        "REQUIRED for cloudsmith boot_partition and rpi downloads (e.g. "
        "'make_parameters.txt', 'rpi_archives_properties.txt'); nebula does not "
        "infer it.",
    },
)
def download_boot_files(
    c,
    source="local_fs",
    source_root=None,
    branch="release",
    yamlfilename="/etc/default/nebula",
    board_name=None,
    filetype="boot_partition",
    url_template=None,
    cloudsmith_auth=None,
    version=None,
    cloudsmith_repo=None,
    cloudsmith_marker=None,
):

    """Download bootfiles for a specific development system"""
    # The Cloudsmith repo and marker are both required (and never inferred by
    # nebula) when downloading boot_partition or rpi files from Cloudsmith.
    if source == "cloudsmith" and filetype in ("boot_partition", "rpi"):
        if not cloudsmith_repo:
            raise Exception(
                f"--cloudsmith-repo is required for cloudsmith {filetype} "
                "downloads (e.g. --cloudsmith-repo sdg-linux-rpi)."
            )
        if not cloudsmith_marker:
            raise Exception(
                f"--cloudsmith-marker is required for cloudsmith {filetype} "
                "downloads (e.g. --cloudsmith-marker rpi_archives_properties.txt)."
            )

    d = nebula.downloader(
        yamlfilename=yamlfilename,
        board_name=board_name,
        cloudsmith_auth=cloudsmith_auth,
    )
    try:
        file = {
            "firmware": None,
            "boot_partition": None,
            "hdl_linux": None,
            "hdl_linux_ci": None,
            "noos": None,
            "microblaze": None,
            "rpi": None,
        }
        file[filetype] = True
    except Exception:
        raise Exception("Filetype no supported.")

    d.download_boot_files(
        board_name,
        source,
        source_root,
        branch,
        firmware=file["firmware"],
        boot_partition=file["boot_partition"],
        noos=file["noos"],
        microblaze=file["microblaze"],
        rpi=file["rpi"],
        url_template=url_template,
        version=version,
        cloudsmith_repo=cloudsmith_repo,
        cloudsmith_marker=cloudsmith_marker,
    )


@task(
    help={
        "toolbox": "Name of toolbox to download",
        "branch": "Name of branch to download",
        "build": "Name of build to download",
        "target_fmc": "Name of target FMC. Default: None",
        "target_fpga": "Name of target FPGA. Default: None",
        "download_folder": "Name of folder to download files to. Default: ml_bootbins",
        "root": "Name of root folder to download files to. Default: dev",
        "skip_download": "If True, skip downloading files. Default: False",
    },
)
def download_generate_matlab_bootbins(
    c,
    toolbox,
    branch,
    build,
    target_fmc=None,
    target_fpga=None,
    download_folder="ml_bootbins",
    root="dev",
    skip_download=False,
):
    """Download MATLAB generated bootfiles for a specific development system"""
    from nebula.downloader import download_matlab_generate_bootbin

    filenames, rd_names = download_matlab_generate_bootbin(
        root,
        toolbox,
        branch,
        build,
        target_fmc,
        target_fpga,
        download_folder,
        skip_download,
    )
    print("Downloaded files:")
    for rd_name, filename in zip(rd_names, filenames):
        print(filename, " | ", rd_name)


@task(
    help={
        "folder": "Name of folder of local BOOT.BIN files",
    },
)
def download_generate_bootbin_map_file(
    c,
    folder,
):
    """Generate map between local BOOT.BIN files and their reference design names"""
    from nebula.downloader import generate_bootbin_map_file

    filenames, rd_names = generate_bootbin_map_file(folder)
    print("BOOT.BIN file map:")
    for rd_name, filename in zip(rd_names, filenames):
        print(filename, " | ", rd_name)
    with open("mapping.txt", "w") as f:
        for rd_name, filename in zip(rd_names, filenames):
            if rd_name is not None and filename is not None:
                f.write(filename + " | " + rd_name + "\n")
    print("Mapping file saved to mapping.txt")


@task(
    help={
        "url": "Artifactory url to path with info.txt",
        "field": "Field to show. Will show all if None."
        + " Available: built_projects, BRANCH,PR_ID,TIMESTAMP,DIRECTION,Triggered by, COMMIT SHA, COMMIT_DATE",
        "csv": "Print to console as csv",
    },
)
def download_info_txt(
    c,
    url,
    field=None,
    csv=True,
):
    """Download info.txt and print value to console"""
    from nebula.downloader import get_info_txt

    build_info = get_info_txt(url)
    to_show = build_info
    if field:
        if field in build_info.keys():
            to_show = {field: build_info[field]}
        else:
            raise Exception(f"'{field}' not a valid field")
    if csv:
        if "built_projects" in to_show.keys():
            if len(to_show.keys()) == 1:
                to_show["built_projects"] = ",".join(to_show["built_projects"])
            else:
                to_show["built_projects"] = "#".join(to_show["built_projects"])

        if len(to_show.keys()) != 1:
            print(",".join(to_show.keys()))
        print(",".join(to_show.values()))
    else:
        print(to_show)


dl = Collection("dl")
dl.add_task(download_sdcard, "sdcard")
dl.add_task(download_boot_files, "bootfiles")
dl.add_task(download_generate_matlab_bootbins, "matlab_bootbins")
dl.add_task(download_generate_bootbin_map_file, "bootbin_map")
dl.add_task(download_info_txt, "info_txt")


#############################################
@task(
    help={
        "repo": "Name of repo",
        "branch": "Git branch name. Default is master",
        "project": "Name of HDL project",
        "board": "Name of development board",
        "def_config": "Kernel def config",
        "githuborg": "Github organization string. Default to analogdevicesinc",
        "vivado_version": "Vivado version (ex: 2018.2). Defaults to determine from source/release",
    },
)
def repo(
    c,
    repo,
    branch="master",
    project=None,
    board=None,
    def_config=None,
    githuborg="analogdevicesinc",
    vivado_version=None,
):
    """Clone and build git project"""
    if vivado_version == "Inherit":
        vivado_version = None
    p = nebula.builder()
    p.vivado_override = vivado_version
    p.analog_clone_build(
        repo,
        branch,
        project,
        board,
        def_config,
        githuborg,
    )


builder = Collection("build")
builder.add_task(repo)


#############################################
@task(
    help={
        "pdutype": "Type of PDU used. Current options: cyberpower, vesync",
        "outlet": "Outlet index of which dev board is connected",
        "pduip": "IP address of PDU (optional)",
        "username": "Username of PDU service (optional)",
        "password": "Password of PDU service (optional)",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def power_cycle(
    c,
    pdutype=None,
    outlet=None,
    pduip=None,
    username=None,
    password=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Reboot board with PDU"""
    p = nebula.pdu(
        pdu_type=pdutype,
        pduip=pduip,
        outlet=outlet,
        username=username,
        password=password,
        yamlfilename=yamlfilename,
        board_name=board_name,
    )

    p.power_cycle_board()


#############################################
@task(
    help={
        "pdutype": "Type of PDU used. Current options: cyberpower, vesync",
        "outlet": "Outlet index of which dev board is connected",
        "onoff": "Turn on or off the outlet. Options: on, off",
        "pduip": "IP address of PDU (optional)",
        "username": "Username of PDU service (optional)",
        "password": "Password of PDU service (optional)",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def power_onoff(
    c,
    pdutype=None,
    outlet=None,
    onoff=None,
    pduip=None,
    username=None,
    password=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Power board on or off with PDU"""
    p = nebula.pdu(
        pdu_type=pdutype,
        pduip=pduip,
        outlet=outlet,
        username=username,
        password=password,
        yamlfilename=yamlfilename,
        board_name=board_name,
    )
    if onoff not in ["on", "off"]:
        print("Invalid option for onoff. Options: on, off")
        return
    if onoff == "on":
        p.power_up_board()
    else:
        p.power_down_board()


pdu = Collection("pdu")
pdu.add_task(power_cycle)
pdu.add_task(power_onoff)


#############################################
@task()
def gen_config(c):
    """Generate YAML configuration interactively"""
    try:
        h = nebula.helper()
        h.create_config_interactive()
        del h
    except Exception as ex:
        print(ex)


@task(
    help={
        "section": "Section of yaml to update",
        "field": "Field of section of yaml to update",
        "value": "New field value. If none if given field is only printed",
        "yamlfilename": "Path to yaml config file. Default: OS_SPECIFIC",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def update_config(
    c, section, field, value=None, yamlfilename=DEFAULT_NEBULA_CONFIG, board_name=None
):
    """Update or read field of existing yaml config file"""
    h = nebula.helper()
    h.update_yaml(
        configfilename=yamlfilename,
        section=section,
        field=field,
        new_value=value,
        board_name=board_name,
    )


@task(
    help={
        "outfile": "Output file name",
        "netbox_ip": "IP of netbox server",
        "netbox_port": "Port netbox is running on the netbox server",
        "netbox_token": "Token for authenticating API requests",
        "netbox_baseurl": "baseurl pointing to netbox instance (if exist)",
        "jenkins_agent": "Target Jenkins agent to generate config to",
        "board_name": "Target board to generate config from, takes higher priority over jenkins_agent",
        "include_variants": "Include variant devices indicated on device config context",
        "include_children": "Include children devices defined on the device bays",
        "devices_status": "Select only devices with the specified device status defined in netbox",
        "devices_role": "Select only devices with the specified device role defined in netbox",
        "devices_tag": "Select only devices with the specified device tag defined in netbox",
        "template": "Template for config generation",
    },
)
def gen_config_netbox(
    c,
    outfile="nebula",
    netbox_ip="localhost",
    netbox_token="0123456789abcdef0123456789abcdef01234567",
    netbox_port=None,
    netbox_baseurl=None,
    jenkins_agent=None,
    board_name=None,
    include_variants=True,
    include_children=True,
    devices_status="active",
    devices_role="fpga-dut",
    devices_tag=None,
    template=None,
):
    """Generate YAML configuration from netbox"""
    h = nebula.helper()
    h.create_config_from_netbox(
        outfile=outfile,
        netbox_ip=netbox_ip,
        netbox_port=netbox_port,
        netbox_baseurl=netbox_baseurl,
        netbox_token=netbox_token,
        jenkins_agent=jenkins_agent,
        board_name=board_name,
        include_variants=include_variants,
        include_children=include_children,
        devices_status=devices_status,
        devices_role=devices_role,
        devices_tag=devices_tag,
        template=template,
    )


#############################################
@task(
    help={
        "system_top_bit_path": "Path to system_top.bit",
        "bootbinpath": "Path to BOOT.BIN.",
        "uimagepath": "Path to kernel image.",
        "devtreepath": "Path to devicetree.",
        "folder": "Resource folder containing BOOT.BIN, kernel, device tree, and system_top.bit.\nOverrides other setting",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
        "sdcard": "Will use bootfiles from sd card if set to true",
    },
)
def update_boot_files_jtag_manager(
    c,
    system_top_bit_path="system_top.bit",
    bootbinpath="BOOT.BIN",
    uimagepath="uImage",
    devtreepath="devicetree.dtb",
    folder=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
    sdcard=False,
):
    """Update boot files through JTAG (Assuming board is running)"""
    m = nebula.manager(configfilename=yamlfilename, board_name=board_name)
    # m.board_reboot_jtag_uart()

    if not folder:
        m.board_reboot_auto(
            system_top_bit_path=system_top_bit_path,
            bootbinpath=bootbinpath,
            uimagepath=uimagepath,
            devtreepath=devtreepath,
        )
    else:
        m.board_reboot_auto_folder(folder, design_name=board_name, jtag_mode=True)


@task(
    help={
        "system_top_bit_path": "Path to system_top.bit",
        "bootbinpath": "Path to BOOT.BIN.",
        "uimagepath": "Path to kernel image.",
        "devtreepath": "Path to devicetree.",
        "folder": "Resource folder containing BOOT.BIN, kernel, device tree, and system_top.bit.\nOverrides other setting",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
        "sdcard": "No arguments required. If set, reference files is obtained from SD card.",
    },
)
def recovery_device_manager(
    c,
    system_top_bit_path="system_top.bit",
    bootbinpath="BOOT.BIN",
    uimagepath="uImage",
    devtreepath="devicetree.dtb",
    folder=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
    sdcard=False,
):
    """Recover device through many methods (Assuming board is running)"""
    m = nebula.manager(configfilename=yamlfilename, board_name=board_name)

    if not folder:
        m.board_reboot_auto(
            system_top_bit_path=system_top_bit_path,
            bootbinpath=bootbinpath,
            uimagepath=uimagepath,
            devtreepath=devtreepath,
            sdcard=sdcard,
            recover=True,
        )
    else:
        m.board_reboot_auto_folder(folder, sdcard, design_name=board_name, recover=True)


@task(
    help={
        "vivado_version": "Vivado tool version. Default: 2021.1.",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def board_diagnostics_manager(
    c,
    vivado_version="2021.1",
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Diagnose board using nebula classes"""
    m = nebula.manager(
        configfilename=yamlfilename,
        board_name=board_name,
        vivado_version=vivado_version,
    )
    if board_name not in ["m2k", "pluto"]:
        if not m.jtag_use:
            raise Exception("JTAG not initialized")


@task(
    help={
        "system_top_bit_path": "Path to system_top.bit",
        "bootbinpath": "Path to BOOT.BIN.",
        "uimagepath": "Path to kernel image.",
        "devtreepath": "Path to devicetree.",
        "folder": "Resource folder containing BOOT.BIN, kernel, device tree, and system_top.bit.\nOverrides other setting",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
        "sdcard": "Get boot files from the sdcard",
    },
)
def update_boot_files_manager(
    c,
    system_top_bit_path="system_top.bit",
    bootbinpath="BOOT.BIN",
    uimagepath="uImage",
    devtreepath="devicetree.dtb",
    folder=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
    sdcard=False,
):
    """Update boot files through u-boot menu (Assuming board is running)"""
    m = nebula.manager(configfilename=yamlfilename, board_name=board_name)

    if not folder:
        m.board_reboot_auto(
            system_top_bit_path=system_top_bit_path,
            bootbinpath=bootbinpath,
            uimagepath=uimagepath,
            devtreepath=devtreepath,
            sdcard=sdcard,
        )
    else:
        m.board_reboot_auto_folder(folder=folder, sdcard=sdcard, design_name=board_name)


@task(
    help={
        "folder": "Resource folder containing BOOT.BIN, kernel, device tree, and system_top.bit.\nOverrides other setting",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def verify_checksum_manager(
    c,
    folder=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Checks if bootfiles checksum is expected"""
    m = nebula.manager(configfilename=yamlfilename, board_name=board_name)
    m.verify_checksum(folder)


manager = Collection("manager")
manager.add_task(update_boot_files_manager, name="update_boot_files")
manager.add_task(update_boot_files_jtag_manager, name="update_boot_files_jtag")
manager.add_task(recovery_device_manager, name="recovery_device_manager")
manager.add_task(board_diagnostics_manager, name="board_diagnostics")
manager.add_task(verify_checksum_manager, name="verify_checksum")


#############################################
@task(
    help={
        "address": "UART device address (/dev/ttyACMO). If a yaml config exist it will override,"
        + " if no yaml file exists and no address provided auto is used",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def restart_board_uart(
    c, address="auto", yamlfilename="/etc/default/nebula", board_name=None
):
    """Reboot DUT from UART connection assuming Linux is accessible"""
    try:
        u = nebula.uart(
            address=address, yamlfilename=yamlfilename, board_name=board_name
        )
        u.print_to_console = False
        cmd = "reboot"
        u.get_uart_command_for_linux(cmd, "")
        # if addr:
        #     if addr[-1] == "#":
        #         addr = addr[:-1]
        #     print(addr)
        # else:
        #     print("Address not found")
        del u
    except Exception as ex:
        print(ex)


@task(
    help={
        "address": "UART device address (/dev/ttyACMO). If a yaml config exist it will override,"
        + " if no yaml file exists and no address provided auto is used",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def get_ip(c, address="auto", yamlfilename="/etc/default/nebula", board_name=None):
    """Get IP of DUT from UART connection"""
    #     try:
    # YAML will override
    u = nebula.uart(address=address, yamlfilename=yamlfilename, board_name=board_name)
    u.print_to_console = False
    addr = u.get_ip_address()
    del u
    if addr:
        print(addr)
    else:
        raise Exception("Address not found")


#     except Exception as ex:
#         print(ex)


@task(
    help={
        "address": "UART device address (/dev/ttyACMO). If a yaml config exist it will override,"
        + " if no yaml file exists and no address provided auto is used",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def set_local_nic_ip_from_usbdev(
    c, address="auto", yamlfilename="/etc/default/nebula", board_name=None
):
    """Set IP of virtual NIC created from DUT based on found MAC"""
    try:
        import os

        if os.name not in ["nt", "posix"]:
            raise Exception("This command only works on Linux currently")
        u = nebula.uart(
            address=address, yamlfilename=yamlfilename, board_name=board_name
        )
        u.print_to_console = False
        ipaddr = u.get_ip_address()
        if not ipaddr:
            # Try again, sometimes there is junk in terminal
            ipaddr = u.get_ip_address()
        if not ipaddr:
            print("Board IP is not set, must be set first")
            return
        # Get local mac from board
        addr = u.get_local_mac_usbdev()
        addr = addr.replace(":", "")
        addr = addr.replace("\r", "")
        addr = addr.strip()
        # Get IP of virtual nic
        cmd = (
            "ip -4 addr l enx"
            + addr
            + "| grep -v 127 | awk '$1 == \"inet\" {print $2}' | awk -F'/' '{print $1}'"
        )
        out = c.run(cmd)
        local = out.stdout
        local = local.replace("\r", "").replace("\n", "").strip()
        # Compare against local
        ipaddrs = ipaddr.split(".")
        do_not_set = False
        if local:
            remotesub = ".".join(ipaddrs[:-1])
            locals = local.split(".")
            localsub = ".".join(locals[:-1])
            do_not_set = remotesub == localsub
            if do_not_set:
                ipaddrs = local

        if not do_not_set:
            # Create new address
            ipaddrs[-1] = str(int(ipaddrs[-1]) + 9)
            ipaddrs = ".".join(ipaddrs)
            cmd = "ifconfig enx" + addr + " " + ipaddrs
            c.run(cmd)

        print("Local IP Set:", ipaddrs, "Remote:", ipaddr)
        del u
    except Exception as ex:
        raise ex


@task(
    help={
        "address": "UART device address (/dev/ttyACMO). If a yaml config exist it will override,"
        + " if no yaml file exists and no address provided auto is used",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def get_carriername(
    c, address="auto", yamlfilename="/etc/default/nebula", board_name=None
):
    """Get Carrier (FPGA) name of DUT from UART connection"""
    try:
        u = nebula.uart(
            address=address, yamlfilename=yamlfilename, board_name=board_name
        )
        u.print_to_console = False
        cmd = "cat /sys/firmware/devicetree/base/model"
        addr = u.get_uart_command_for_linux(cmd, "")
        if addr:
            if addr[-1] == "#":
                addr = addr[:-1]
            addr = addr.split("\x00")
            if "@" in addr[-1]:
                addr = addr[:-1]
            addr = "-".join(addr)
            print(addr)
        else:
            print("Address not found")
        del u
    except Exception as ex:
        print(ex)


@task(
    help={
        "address": "UART device address (/dev/ttyACMO). If a yaml config exist it will override,"
        + " if no yaml file exists and no address provided auto is used",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def get_mezzanine(
    c, address="auto", yamlfilename="/etc/default/nebula", board_name=None
):
    """Get Mezzanine (FMC) name of DUT from UART connection"""
    try:
        u = nebula.uart(
            address=address, yamlfilename=yamlfilename, board_name=board_name
        )
        u.print_to_console = False
        cmd = "find /sys/ -name eeprom | xargs fru-dump -b -i | grep Part Number"
        addr = u.get_uart_command_for_linux(cmd, "")
        if addr:
            if addr[-1] == "#":
                addr = addr[:-1]
            print(addr)
        else:
            print("Address not found")
        del u
    except Exception as ex:
        print(ex)


@task(
    help={
        "address": "UART device address (/dev/ttyACMO). If a yaml config exist it will override,"
        + " if no yaml file exists and no address provided auto is used",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
        "period": "Waiting time in seconds",
    },
)
def get_uart_log(
    c, address="auto", yamlfilename="/etc/default/nebula", board_name=None, period=120
):
    """Read UART boot message on no-OS builds."""
    u = nebula.uart(
        address=address, yamlfilename=yamlfilename, board_name=board_name, period=period
    )
    u.get_uart_boot_message()


@task(
    help={
        "nic": "Network interface name to set. Default is eth0",
        "address": "UART device address (/dev/ttyACMO). If a yaml config exist it will override,"
        + " if no yaml file exists and no address provided auto is used",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def set_dhcp(
    c, address="auto", nic="eth0", yamlfilename="/etc/default/nebula", board_name=None
):
    """Set board to use DHCP for networking from UART connection"""
    try:
        u = nebula.uart(
            address=address, yamlfilename=yamlfilename, board_name=board_name
        )
        u.print_to_console = False
        u.request_ip_dhcp()
        del u
    except Exception as ex:
        print(ex)


@task(
    help={
        "ip": "IP Address to set NIC to",
        "nic": "Network interface name to set. Default is eth0",
        "address": "UART device address (/dev/ttyACMO). If a yaml config exist it will override,"
        + " if no yaml file exists and no address provided auto is used",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    },
)
def set_static_ip(
    c,
    ip,
    address="auto",
    nic="eth0",
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Set Static IP address of board of DUT from UART connection"""
    try:
        u = nebula.uart(
            address=address, yamlfilename=yamlfilename, board_name=board_name
        )
        u.print_to_console = False
        u.set_ip_static(ip, nic)
        del u
    except Exception as ex:
        print(ex)


@task(
    help={
        "system_top_bit_filename": "Path to system_top.bit.",
        "uimagepath": "Path to kernel image.",
        "devtreepath": "Path to devicetree.",
        "address": "UART device address (/dev/ttyACMO). If a yaml config exist it will override,"
        + " if no yaml file exists and no address provided auto is used",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "reboot": "Reboot board from linux console to get to u-boot menu. Default False",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    }
)
def update_boot_files_uart(
    c,
    system_top_bit_filename,
    uimagepath,
    devtreepath,
    address=None,
    yamlfilename="/etc/default/nebula",
    reboot=False,
    board_name=None,
):
    """Update boot files through u-boot menu (Assuming board is running)"""
    u = nebula.uart(address=address, yamlfilename=yamlfilename, board_name=board_name)
    u.print_to_console = False
    if reboot:
        u._write_data("reboot")
        time.sleep(4)
    u.update_boot_files_from_running(
        system_top_bit_filename=system_top_bit_filename,
        kernel_filename=uimagepath,
        devtree_filename=devtreepath,
    )


uart = Collection("uart")
uart.add_task(restart_board_uart, name="restart_board")
uart.add_task(get_ip)
uart.add_task(set_dhcp)
uart.add_task(set_static_ip)
uart.add_task(get_carriername)
uart.add_task(get_mezzanine)
uart.add_task(get_uart_log)
uart.add_task(update_boot_files_uart, name="update_boot_files")
uart.add_task(set_local_nic_ip_from_usbdev)


#############################################
@task(
    help={
        "ip": "IP address of board",
        "user": "Board username. Default: root",
        "password": "Password for board. Default: analog",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    }
)
def check_dmesg(c, ip, user="root", password="analog", board_name=None):
    """Download and parse remote board's dmesg log
    Three log files will be produced:
        dmesg.log - Full dmesg
        dmesg_err.log - dmesg errors only
        dmesg_warn.log - dmesg warnings only
    """
    n = nebula.network(
        dutip=ip, dutusername=user, dutpassword=password, board_name=board_name
    )
    (e, _) = n.check_dmesg()
    if e:
        raise Exception("Errors found in dmesg log. Check dmesg_err.log file")


@task(
    help={
        "ip": "IP address of board",
        "user": "Board username. Default: root",
        "password": "Password for board. Default: analog",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    }
)
def check_systemd(c, ip, user="root", password="analog", board_name=None):
    """Collect and parse remote board's systemd service states
    Four log files will be produced:
        systemd_services.log - All service units
        systemd_failed.log - Failed services, excluding those in systemd_rejects.txt
        systemd_inactive.log - Inactive services only
        systemd_enabled.log - Enabled service unit files
    """
    n = nebula.network(
        dutip=ip, dutusername=user, dutpassword=password, board_name=board_name
    )
    (e, _) = n.check_systemd()
    if e:
        raise Exception("Failed systemd services found. Check systemd_failed.log file")


@task(
    help={
        "ip": "IP address of board",
        "user": "Board username. Default: root",
        "password": "Password for board. Default: analog",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    }
)
def restart_board(
    c,
    ip=None,
    user=None,
    password=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Reboot development system over IP"""
    n = nebula.network(
        dutip=ip,
        dutusername=user,
        dutpassword=password,
        yamlfilename=yamlfilename,
        board_name=board_name,
    )
    n.reboot_board(bypass_sleep=True)


@task(
    help={
        "ip": "IP address of board. Default from yaml",
        "user": "Board username. Default: root",
        "password": "Password for board. Default: analog",
        "bootbinpath": "Path to BOOT.BIN. Optional",
        "uimagepath": "Path to kernel image. Optional",
        "devtreepath": "Path to devicetree. Optional",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    }
)
def update_boot_files(
    c,
    ip=None,
    user="root",
    password="analog",
    bootbinpath=None,
    uimagepath=None,
    devtreepath=None,
    board_name=None,
):
    """Update boot files on SD Card over SSH"""
    n = nebula.network(
        dutip=ip, dutusername=user, dutpassword=password, board_name=board_name
    )
    n.update_boot_partition(
        bootbinpath=bootbinpath, uimagepath=uimagepath, devtreepath=devtreepath
    )


@task(
    help={
        "ip": "IP address of board. Default from yaml",
        "user": "Board username. Default: root",
        "password": "Password for board. Default: analog",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    }
)
def run_diagnostics(
    c,
    ip=None,
    user="root",
    password="analog",
    board_name=None,
):
    """Run adi_diagnostics and fetch result"""
    n = nebula.network(
        dutip=ip, dutusername=user, dutpassword=password, board_name=board_name
    )
    n.run_diagnostics()


@task(
    help={
        "ip": "IP address of board. Default from yaml",
        "user": "Board username. Default: root",
        "password": "Password for board. Default: analog",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
        "command": "Shell command to run via ssh. Supports linux systems for now.",
        "ignore_exception": "Ignore errors encountered on the remote side.",
        "retries": "Number of execution attempts",
    }
)
def run_command(
    c,
    ip=None,
    user=None,
    password=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
    command=None,
    ignore_exception=False,
    retries=3,
):
    """Run command on remote via ip"""
    n = nebula.network(
        dutip=ip,
        dutusername=user,
        dutpassword=password,
        yamlfilename=yamlfilename,
        board_name=board_name,
    )
    n.run_ssh_command(command, ignore_exception, retries)


@task(
    help={
        "ip": "IP address of board. Default from yaml",
        "user": "Board username. Default: root",
        "password": "Password for board. Default: analog",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
    }
)
def check_board_booted(
    c,
    ip=None,
    user=None,
    password=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
):
    """Check if board has booted through network ping and ssh"""
    n = nebula.network(
        dutip=ip,
        dutusername=user,
        dutpassword=password,
        yamlfilename=yamlfilename,
        board_name=board_name,
    )
    n.check_board_booted()


net = Collection("net")
net.add_task(restart_board)
net.add_task(update_boot_files)
net.add_task(check_dmesg)
net.add_task(check_systemd)
net.add_task(run_diagnostics)
net.add_task(run_command)
net.add_task(check_board_booted)

#############################################


@task(
    help={
        "reason": "Reason why board will be disabled",
        "failure": "Set to true to set device status to Failure rather than Offline",
        "netbox_ip": "IP address of netbox instance",
        "netbox_port": "Network port of netbox instance",
        "netbox_token": "Netbox access token",
        "netbox_baseurl": "URL base for the netbox service",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
        "load_config": "Load configuration parameters from yamlfilename. Default: true",
        "power_off": "Power off the board using PDU. Default: False",
    }
)
def disable_board(
    c,
    reason,
    failure=False,
    netbox_ip=None,
    netbox_port=None,
    netbox_token=None,
    netbox_baseurl=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
    load_config=True,
    power_off=False,
):
    """Change status to offline and log reason to journal"""
    nb = nebula.netbox(
        ip=netbox_ip,
        port=netbox_port,
        token=netbox_token,
        base_url=netbox_baseurl,
        yamlfilename=yamlfilename,
        board_name=board_name,
        load_config=load_config,
    )
    device = nebula.NetboxDevice(nb)
    device.disable(reason, failure)

    # power off board
    if power_off:
        p = nebula.pdu(
            yamlfilename=yamlfilename,
            board_name=board_name,
        )
        p.power_down_board()


@task(
    help={
        "reason": "Reason why board will be enabled",
        "netbox_ip": "IP address of netbox instance",
        "netbox_port": "Network port of netbox instance",
        "netbox_token": "Netbox access token",
        "netbox_baseurl": "URL base for the netbox service",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
        "load_config": "Load configuration parameters from yamlfilename. Default: true",
        "power_on": "Power on the board using PDU. Default: False",
    }
)
def enable_board(
    c,
    reason,
    netbox_ip=None,
    netbox_port=None,
    netbox_token=None,
    netbox_baseurl=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
    load_config=True,
    power_on=False,
):
    """Change status to active and log reason to journal"""
    nb = nebula.netbox(
        ip=netbox_ip,
        port=netbox_port,
        token=netbox_token,
        base_url=netbox_baseurl,
        yamlfilename=yamlfilename,
        board_name=board_name,
        load_config=load_config,
    )
    device = nebula.NetboxDevice(nb)
    device.enable(reason)

    # power on board
    if power_on:
        p = nebula.pdu(
            yamlfilename=yamlfilename,
            board_name=board_name,
        )
        p.power_up_board()


@task(
    help={
        "netbox_ip": "IP address of netbox instance",
        "netbox_port": "Network port of netbox instance",
        "netbox_token": "Netbox access token",
        "netbox_baseurl": "URL base for the netbox service",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
        "load_config": "Load configuration parameters from yamlfilename. Default: true",
        "fail_if_inactive": "Raise exception if board is not active",
    }
)
def board_status(
    c,
    netbox_ip=None,
    netbox_port=None,
    netbox_token=None,
    netbox_baseurl=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
    load_config=True,
    fail_if_inactive=False,
):
    """Get device status."""
    nb = nebula.netbox(
        ip=netbox_ip,
        port=netbox_port,
        token=netbox_token,
        base_url=netbox_baseurl,
        yamlfilename=yamlfilename,
        board_name=board_name,
        load_config=load_config,
    )
    device = nebula.NetboxDevice(nb)
    log.info(f"{board_name} status is {device.status()}")
    print(device.status())
    if fail_if_inactive:
        if not str(device.status()) == "Active":
            raise Exception(f"{board_name} not Active")
    return


@task(
    help={
        "kind": "Kind of comment, can be info, success, warning, danger",
        "comment": "Comment to be logged to board journal",
        "netbox_ip": "IP address of netbox instance",
        "netbox_port": "Network port of netbox instance",
        "netbox_token": "Netbox access token",
        "netbox_baseurl": "URL base for the netbox service",
        "yamlfilename": "Path to yaml config file. Default: /etc/default/nebula",
        "board_name": "Name of DUT design (Ex: zynq-zc706-adv7511-fmcdaq2). Require for multi-device config files",
        "load_config": "Load configuration parameters from yamlfilename. Default: true",
    }
)
def log_journal(
    c,
    kind,
    comment,
    netbox_ip=None,
    netbox_port=None,
    netbox_token=None,
    netbox_baseurl=None,
    yamlfilename="/etc/default/nebula",
    board_name=None,
    load_config=True,
):
    """Log comment to journal"""
    nb = nebula.netbox(
        ip=netbox_ip,
        port=netbox_port,
        token=netbox_token,
        base_url=netbox_baseurl,
        yamlfilename=yamlfilename,
        board_name=board_name,
        load_config=load_config,
    )
    device = nebula.NetboxDevice(nb)
    device.write_journal(kind=kind, comments=comment)


netbox = Collection("netbox")
netbox.add_task(enable_board)
netbox.add_task(disable_board)
netbox.add_task(board_status)
netbox.add_task(log_journal)

#############################################


@task(
    help={
        "level": "Set log level. Default is DEBUG",
    }
)
def show_log(c, level="DEBUG"):
    """Show log for all following tasks"""
    log = logging.getLogger("nebula")
    log.setLevel(getattr(logging, level))
    log = logging.getLogger()
    root_handler = log.handlers[0]
    root_handler.addFilter(MyFilter())
    root_handler.setFormatter(
        logging.Formatter("%(levelname)s | %(name)s : %(message)s")
    )


ns = Collection()
ns.add_task(gen_config)
ns.add_task(show_log)
ns.add_task(update_config)
ns.add_task(gen_config_netbox)

ns.add_collection(builder)
ns.add_collection(uart)
ns.add_collection(net)
ns.add_collection(pdu)
ns.add_collection(manager)
ns.add_collection(dl)
ns.add_collection(cov)
ns.add_collection(driver)
ns.add_collection(info)
ns.add_collection(jtag)
ns.add_collection(usbsdmux)
ns.add_collection(netbox)
