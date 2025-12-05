/*
 * Multi-Head Sonar Example
 * Connect to an ethernet connected sonar, acquire and save pings on all heads
 * Note: Copy dll files from lib folder to output folder before running project.
 */

#include <stdio.h>
#include <string.h>
#include <cstdio>

#include <bvt_sdk.h>
#include <experimental/filesystem>

#define MAX_SONAR_HEADS  (6)

using std::experimental::filesystem::directory_iterator;

int head_num = 4;

char destination[200];
int img_num = 0;
char img_name[50];
int jet_image_num = 0;
char file_name[] = "/home/perseo/Desktop/SonarImaging/out.son";
char new_img_name[100];
int file_num = 0;
char DataFile[] = "../../test_data/swimmer.son";

int main( int argc, char *argv[] )
{
	sprintf(destination,"/home/perseo/Desktop/SonarFiles/head%d/", head_num);

	for (const auto &file: directory_iterator(destination)){
		//File = file.path();
		file_num++;
	}
	int ret;
	
	// Create a new BVTSonar Object
	BVTSonar son = BVTSonar_Create();
	if( son == NULL )
	{
		printf("BVTSonar_Create: failed\n");
		return 1;
	}

	// Open the live sonar
	if(argc == 2) strcpy(DataFile, argv[1]);

	ret = BVTSonar_Open(son, "NET", "192.168.1.45");
	if( ret != 0 )
	{
		printf("BVTSonar_Open: ret=%s\n", BVTError_GetString(ret) );
		return 1;
	}

	ret = BVTSonar_Open(son, "FILE", DataFile);
	if(ret != 0)
	{
		printf("BVTSonar_Open: ret=%d\n", ret);
	       return 1;	
	}

	BVTHead son_heads[MAX_SONAR_HEADS];

    int headcount;
    BVTSonar_GetHeadCount(son, &headcount);
    //printf("The sonar has %d heads.\n", headcount);


	// Get each head, and set the range
	for( int i = 0; i < headcount; i++ )
	{
		// Get the first head
		ret = BVTSonar_GetHead(son, i, &son_heads[i]);
		if( ret != 0 )
		{
            // Some sonars will return more heads than they actually have,
            // though shouldn't be the case with multiple head sonars.
            printf("BVTSonar_GetHead for head %d: ret=%s\n", i, BVTError_GetString(ret) );
            headcount = i;
            break;
		}else
        {
            // Set the range window to be 1m to 40m
            BVTHead_SetRange(son_heads[i], 1, 40);

			float actual_range_min;
			ret = BVTHead_GetStartRange(son_heads[i], &actual_range_min);
			if( ret != 0)
			{
				printf("BVTHead_GetStartRange for head %d: ret=%s\n", i, BVTError_GetString(ret));
			}else{
				printf("Start Range for head %d is %f [m]\n", i, actual_range_min);
			}

			float actual_range_max;
			ret = BVTHead_GetStopRange(son_heads[i], &actual_range_max);
			if( ret != 0)
			{
				printf("BVTHead_GetMaximumRange for head %d: ret=%s\n", i, BVTError_GetString(ret));
			}else{
				printf("Stop Range for head %d is %f [m]\n", i, actual_range_max);
				printf("\n");
			}

			float range_min;
			ret = BVTHead_GetMinimumRange(son_heads[i], &range_min);
			if( ret != 0)
			{
				printf("BVTHead_GetMinimumRange for head %d: ret=%s\n", i, BVTError_GetString(ret));
			}else{
				printf("Minimum Range for head %d is %f [m]\n", i, range_min);
			}

			float range_max;
			ret = BVTHead_GetMaximumRange(son_heads[i], &range_max);
			if( ret != 0)
			{
				printf("BVTHead_GetMaximumRange for head %d: ret=%s\n", i, BVTError_GetString(ret));
			}else{
				printf("Maximum Range for head %d is %f [m]\n", i, range_max);
				printf("\n");
			}
        }
	}

	////////////////////////////////////////////////
	// Create a file "sonar" to save some pings to
	BVTSonar file = BVTSonar_Create();
	if( file == NULL )
	{
		printf("BVTSonar_Create: failed\n");
		return 1;
	}
	
	// Create the file, which "clones" the live sonar parameters to the 
	// file "sonar." 
	ret = BVTSonar_CreateFile(file, "./out.son", son, "");
	if( ret != 0 )
	{
		printf("BVTSonar_CreateFile: ret=ret=%s\n", BVTError_GetString(ret) );
		return 1;
	}
	// Get each of the file heads
	BVTHead file_heads[MAX_SONAR_HEADS];
	for ( int i = 0; i < headcount; i++ )
	{
		ret = BVTSonar_GetHead(file, i, &file_heads[i]);
		if( ret != 0 )
		{
			printf("BVTSonar_GetHead: ret=%s\n", BVTError_GetString(ret) );
			return 1;
		}
	}

	BVTColorMapper mapper;
	mapper = BVTColorMapper_Create();
	if (mapper == NULL)
	{
		printf("BVTColorMapper_Create: failed\n");
		return 1;
	}

	ret = BVTColorMapper_Load(mapper, "./colormaps/bone.cmap");
	if (ret != 0){
		printf("BVTColorMapper_Load: ret=%d\n", ret);
		return 1;
	}
	
	BVTHead head = NULL;
	ret = BVTSonar_GetHead(son, head_num, &head);
	if( ret != 0 )
	{
		printf("BVTSonar_GetHead: ret=%d\n", ret);
		return 1;
	}

    BVTImageGenerator ig = BVTImageGenerator_Create();
    BVTImageGenerator_SetHead(ig, head);
	ret = BVTImageGenerator_SetImageResolutionPolicy(ig, 1);
	if( ret != 0 )
	{
		printf("BVTImageGenerator_SetImageResolutionPolicy: ret=%d\n", ret);
		return 1;
	}

	while(1){
		////////////////////////////////////////////////
		// Now, let's go get some pings!
		BVTPing ping = NULL;

		ret = BVTHead_GetPing (son_heads[head_num], -1, &ping );
		if( ret != 0 )
		{
			printf("BVTHead_GetPing: ret=%s\n", BVTError_GetString(ret) );
			return 1;
		}

		ret = BVTHead_PutPing(file_heads[head_num], ping);
		if( ret != 0 )
		{
			printf("BVTHead_PutPing: ret=%s\n", BVTError_GetString(ret) );
			return 1;
		}

		// Generate an image from the ping
		BVTMagImage img;
		ret = BVTImageGenerator_GetImageXY(ig, ping, &img);
		if( ret != 0 )
		{
			printf("BVTImageGenerator_GetImageXY: ret=%d\n", ret);
			return 1;
		}
		sprintf(img_name,"img_%d.ppm",img_num);	

		BVTColorImage cimg;
		ret = BVTColorMapper_MapImage(mapper, img, &cimg);
		if (ret!=0){
			printf("BVTColorMapper_MapImage: ret=%d\n",ret);
			return 1;
		}

		ret = BVTColorImage_SavePPM(cimg, img_name);
	
		sprintf(new_img_name,"/home/perseo/Desktop/SonarCaptures/head%d/img_head_%d_%d.ppm", head_num, head_num, img_num);
		rename(img_name, new_img_name);
		img_num++;

		// Clean up
		BVTColorImage_Destroy(cimg);
		BVTMagImage_Destroy(img);
		BVTPing_Destroy(ping);		
	}
	BVTColorMapper_Destroy(mapper);
	BVTSonar_Destroy(son);
	return 0;
}
