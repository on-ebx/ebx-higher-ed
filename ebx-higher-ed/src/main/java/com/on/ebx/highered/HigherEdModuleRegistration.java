package com.on.ebx.highered;

import jakarta.servlet.annotation.WebListener;

import com.orchestranetworks.module.ModuleRegistrationListener;

/**
 * Registration of the ebx-higher-ed module. The module serves the Higher Ed People 360 pages and icons
 * (www/people360) under /ebx-higher-ed. The EBX configuration (data models, dataspaces, workflows, perspectives,
 * views, DAM, matching, layouts) is installed by {@link HigherEdAutoInstaller} from the files packaged in WEB-INF.
 */
@WebListener
public final class HigherEdModuleRegistration extends ModuleRegistrationListener
{
}
