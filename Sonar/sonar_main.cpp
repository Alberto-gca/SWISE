/*
 * Multi-Head Sonar Example
 * Connect to an ethernet connected sonar, acquire and save pings on all heads
 * Note: Copy dll files from lib folder to output folder before running project.
 */

#include <stdio.h>
#include <string>
#include <cstdio>

#include <bvt_sdk.h>
#include <experimental/filesystem>

#define MAX_SONAR_HEADS  (6)

using std::experimental::filesystem::directory_iterator;

int head_num = 5;

char destination[200];
int image_num = 0;
int jet_image_num = 0;
char file_name[] = "/home/jetsonrib/Desktop/SonarImaging/out.son";
char new_file_name[100];
int file_num = 0;

int main( void )
{
	sprintf(destination,"/home/jetsonrib/Desktop/SonarFiles/head%d/", head_num);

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
	ret = BVTSonar_Open(son, "NET", "192.168.1.45");
	if( ret != 0 )
	{
		printf("BVTSonar_Open: ret=%s\n", BVTError_GetString(ret) );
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
        }
	}

	while(1){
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
		ret = BVTSonar_CreateFile(file, "out.son", son, "");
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

		////////////////////////////////////////////////
		// Now, let's go get some pings!
		BVTPing ping = NULL;
		BVTHead head = NULL;
		int ping_num = 0;

		//printf("Getting ping %d on head %d\n", ping_num, head_num);

		ret = BVTHead_GetPing (son_heads[head_num], -1, &ping );
		if( ret != 0 )
		{
			printf("BVTHead_GetPing: ret=%s\n", BVTError_GetString(ret) );
			return 1;
		}

		//printf("Ping ready\n");

		ret = BVTHead_PutPing( file_heads[head_num], ping );
		if( ret != 0 )
		{
			printf("BVTHead_PutPing: ret=%s\n", BVTError_GetString(ret) );
			return 1;
		}

		sprintf(new_file_name,"/home/jetsonrib/Desktop/SonarFiles/head%d/out_head_%d_%d.son", head_num, head_num, file_num);
		rename(file_name, new_file_name);
		file_num++;

    		BVTPing_Destroy(ping);
		BVTSonar_Destroy(file);  // This also closes the file properly.
		
	}
	BVTSonar_Destroy(son);
	return 0;
}
